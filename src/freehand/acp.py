"""ACP v1 over newline-delimited JSON-RPC on stdio; no changes to the agent's tools or loop."""
from __future__ import annotations

import base64
import binascii
import contextlib
from concurrent.futures import Future, ThreadPoolExecutor
import json
import os
import queue
import re
import select
import signal
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from freehand import __version__, acp_mcp, connections, control, display, jobs, localcommands, mcp, session, usercommands
from freehand import providercatalog
from freehand.runtime.agent import image_part

MAX_BYTES = 16 * 1024 * 1024


def start_catalog(config: dict, settings: dict) -> Callable | None:
    """Overlap an HTTP catalog lookup with the filesystem work of opening this conversation."""
    target = providercatalog.endpoint(config)
    if target is None or connections.saved_models(config, settings=settings) is not None:
        return None
    connection = config.get("connection_id") or "current"
    future: Future = Future()

    def fetch() -> None:
        try:
            future.set_result(providercatalog.discover(config))
        except Exception as exc:
            future.set_exception(exc)

    def result(current: dict, *, refresh: bool = False):
        if (not refresh and connection == (current.get("connection_id") or "current")
                and target == providercatalog.endpoint(current)):
            return future.result()
        # The controller may have read a newer config. Resolve the route it actually opened.
        return providercatalog.discover(current, refresh=refresh)

    threading.Thread(target=fetch, name="freehand-acp-catalog", daemon=True).start()
    return result


class RpcError(Exception):
    def __init__(self, code: int, message: str):
        self.code, self.message = code, message


def string(obj: dict[str, Any], key: str) -> str:
    value = obj.get(key)
    if not isinstance(value, str) or not value or "\x00" in value:
        raise RpcError(-32602, f"{key} must be a nonempty string.")
    return value


def content(blocks: Any, expand: Callable[[str], str | None] | None = None) -> tuple[str, list[tuple[str, bytes]]]:
    if not isinstance(blocks, list) or not blocks:
        raise RpcError(-32602, "prompt must be a nonempty list of content blocks.")
    texts, images = [], []
    command_index = None
    for block in blocks:
        if not isinstance(block, dict):
            raise RpcError(-32602, "Content blocks must be objects.")
        kind = block.get("type")
        if kind == "text":
            text = block.get("text")
            if not isinstance(text, str):
                raise RpcError(-32602, "Text content must be a string.")
            if command_index is None and text.strip():
                command_index = len(texts)
            texts.append(text)
        elif kind == "resource_link":
            texts.append(f"{string(block, 'name')}: {string(block, 'uri')}")
        elif kind in ("image", "resource"):
            resource = block if kind == "image" else block.get("resource")
            if not isinstance(resource, dict):
                raise RpcError(-32602, "resource must be an object.")
            label = "image" if kind == "image" else string(resource, "uri")
            if kind == "resource" and isinstance(resource.get("text"), str):
                texts.append(f"{label}:\n{resource['text']}")
                continue
            try:
                data = base64.b64decode(string(resource, "data" if kind == "image" else "blob"), validate=True)
            except (ValueError, binascii.Error):
                raise RpcError(-32602, "Invalid base64 content.") from None
            mime = resource.get("mimeType", "")
            if isinstance(mime, str) and mime.startswith("image/"):
                part = image_part(data)
                if not part or not part["image_url"].startswith(f"data:{mime};"):
                    raise RpcError(-32602, "Unsupported image format or mismatched MIME type.")
                images.append((label, data))
            elif kind == "resource":
                try:
                    texts.append(f"{label}:\n{data.decode('utf-8')}")
                except UnicodeDecodeError:
                    raise RpcError(-32602, "Binary resources other than images are not supported.") from None
            else:
                raise RpcError(-32602, "Image content requires a supported image MIME type.")
        else:
            raise RpcError(-32602, "Unsupported prompt content type.")
    if len(images) > control.IMAGES_MAX or not (any(text.strip() for text in texts) or images):
        raise RpcError(-32602, "The prompt is empty or contains too many images (maximum 8).")
    if expand is not None and command_index is not None:
        text = texts[command_index]
        if text.lstrip().startswith("/"):
            texts[command_index] = expand(text) or text
    text = "\n\n".join(texts)
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise RpcError(-32602, "Expanded prompt exceeds 16 MiB.")
    return text, images


class Conversation:
    def __init__(self, ctl: control.Controller, broker: acp_mcp.Broker, write: Callable[[dict], None]):
        self.ctl, self.broker, self.write = ctl, broker, write
        self.lock = threading.RLock()
        self.active = False
        self.cancelled = False
        self.cancel_done = threading.Event()
        self.cancel_done.set()
        self.status = "error"
        self.not_sent = False               # the turn ended before the prompt was recorded
        self.tool: str | None = None
        self.output = ""
        self.finished: threading.Thread | None = None
        ctl.listeners.append(self.event)

    def update(self, **update: Any) -> None:
        self.write({"jsonrpc": "2.0", "method": "session/update",
                    "params": {"sessionId": self.ctl.dir.name, "update": update}})

    def text(self, kind: str, text: str) -> None:
        if text:
            self.update(sessionUpdate=kind, content={"type": "text", "text": text})

    def start_tool(self, event: dict[str, Any]) -> None:
        self.tool = uuid.uuid4().hex
        self.output = ""
        args = event.get("args") or {}
        name = event.get("name", "tool")
        self.update(sessionUpdate="tool_call", toolCallId=self.tool, title=str(args.get("description") or name),
                    kind="execute" if name == "bash" else "other", status="in_progress", rawInput=args)

    def tool_update(self, text: str, status: str) -> None:
        if self.tool:
            self.update(sessionUpdate="tool_call_update", toolCallId=self.tool, status=status,
                        content=[{"type": "content", "content": {"type": "text", "text": text}}])

    def event(self, event: dict[str, Any]) -> None:
        with self.lock:
            if not self.active:
                return
            kind = event["type"]
            if kind in ("text", "reasoning"):
                self.text("agent_message_chunk" if kind == "text" else "agent_thought_chunk", event.get("delta", ""))
            elif kind in ("retry", "transport_fallback"):
                # ACP chunks cannot be retracted; separate a restarted response from its partial predecessor.
                self.text("agent_message_chunk", "\n\n[Retrying the model request; partial output may repeat.]\n\n")
            elif kind == "snapshot_warning":
                self.text("agent_thought_chunk", event["message"])
            elif kind == "tool_start":
                self.start_tool(event)
            elif kind == "tool_output" and self.tool:
                self.output = (self.output + event.get("delta", ""))[:control.OUTPUT_MAX]
                self.tool_update(self.output, "in_progress")
            elif kind == "tool_end":
                self.tool_update(event.get("output", ""), "completed" if event.get("ok") else "failed")
                self.tool = None
            elif kind == "turn_end":
                self.status = event["status"]
                # only a session another process took first ends in an error with the message handed back
                self.not_sent = self.status == "error" and bool(event.get("not_sent"))
                if self.status not in ("replied", "interrupted", "error"):
                    self.text("agent_message_chunk", event.get("summary", ""))

    def prompt(self, rid: Any, blocks: Any, finish: Callable[[Any, dict], None]) -> None:
        text, images = content(blocks, self.expand_command)
        if localcommands.parse(text) and (len(blocks) != 1 or blocks[0].get("type") != "text"
                                           or text.strip() != blocks[0]["text"].strip()):
            raise RpcError(-32602, "Type the local command directly, without attachments.")
        command = localcommands.parse(text)
        if command and command[0] == "automate" and os.environ.get("FREEHAND_ACP_SCHEDULES") != "1":
            raise RpcError(-32602, "Schedule management is disabled for this ACP client.")
        args = jobs.parse(text)
        if args is not None:
            with self.lock:
                if self.active:
                    raise RpcError(-32000, "A prompt is already running in this session.")
                try:
                    result = jobs.run_local(self.ctl, args, may_start=os.environ.get("FREEHAND_ACP_JOBS") == "1")
                except jobs.JobError as exc:
                    raise RpcError(-32602, str(exc)) from None
                self.text("agent_message_chunk", "\n".join("    " + row for row in result.splitlines()))
                finish(rid, {"result": {"stopReason": "end_turn"}})
            return
        with self.lock:
            if self.active:
                raise RpcError(-32000, "A prompt is already running in this session.")
            if not localcommands.parse(text) and session.credentials_problem(self.ctl.agent.cfg):
                raise RpcError(-32000, "Authentication required. Run `freehand login` in a terminal first.")
            self.active, self.cancelled, self.status, self.not_sent = True, False, "error", False
        try:
            result = self.ctl.send(text, images)
            if (result == "started" and len(blocks) == 1 and blocks[0].get("type") == "text"
                    and blocks[0]["text"] == text and not text.lstrip().startswith(("/", "!"))):
                from freehand import memory
                memory.propose(self.ctl.cwd, self.ctl.dir, text)
        except Exception:
            with self.lock:
                self.active = False
            raise

        def wait() -> None:
            self.ctl.worker.join()
            if text.strip().split()[:2] == ["/model-lab", "use"] and not self.cancelled and not self.ctl.closed:
                try:
                    self.update(sessionUpdate="config_option_update", configOptions=self.options(self.models()))
                except (KeyError, ValueError, OSError):
                    pass  # The session may have closed while the local profile was being applied.
            while True:
                self.cancel_done.wait()
                with self.lock:
                    if not self.cancel_done.is_set():
                        continue
                    if self.tool:
                        self.tool_update(self.output, "failed")
                        self.tool = None
                    reasons = {"replied": "end_turn", "done": "end_turn", "stopped_refusal": "refusal",
                               "stopped_max_turns": "max_turn_requests", "context_full": "max_tokens"}
                    if self.not_sent:
                        # -32000 as for the busy check in prompt(): nothing was recorded, so the client may resend
                        reply = {"error": {"code": -32000, "message": "Session is running in another Freehand "
                                                                      "process; the prompt was not sent."}}
                    elif self.cancelled or self.status == "interrupted":
                        reply = {"result": {"stopReason": "cancelled"}}
                    elif self.status in reasons:
                        reply = {"result": {"stopReason": reasons[self.status]}}
                    else:
                        reply = {"error": {"code": -32603,
                                           "message": "The Freehand turn failed or reached a usage limit."}}
                    self.active = False
                    finish(rid, reply)
                    return

        self.finished = threading.Thread(target=wait, name="freehand-acp-prompt", daemon=True)
        self.finished.start()

    def cancel(self) -> None:
        with self.lock:
            if not self.active:
                return
            self.cancelled = True
            self.cancel_done.clear()
        try:
            self.ctl.interrupt()
            self.broker.cancel()
        finally:
            self.cancel_done.set()

    def project_commands(self) -> bool:
        return self.ctl.agent.cfg.get("project_instructions", True) is not False

    def advertise_commands(self) -> None:
        try:
            commands = usercommands.available(self.ctl.cwd, project=self.project_commands())
            available = [{"name": cmd["name"], "description": cmd["description"],
                          "input": {"hint": "Optional arguments"}} for cmd in commands]
        except OSError:
            available = []
        if not self.ctl.closed:
            self.update(sessionUpdate="available_commands_update", availableCommands=available)

    def expand_command(self, text: str) -> str | None:
        return usercommands.expand(self.ctl.cwd, text, project=self.project_commands())

    def models(self, *, settings: dict | None = None, discover: Callable | None = None) -> dict[str, dict[str, Any]]:
        with self.ctl.lock:
            cfg = dict(self.ctl.agent.cfg)
        try:
            listed = connections.model_catalog(cfg, settings=settings, discover=discover)["models"]
        except (LookupError, OSError, ValueError):
            listed = []
        models = {entry["id"]: entry for entry in listed}
        current = cfg["model"]
        current_entry = models.pop(current, None)
        if current_entry is None:
            current_entry = {"name": current, "efforts": session.model_efforts(cfg, current)}
        return {current: current_entry, **models}

    def options(self, models: dict[str, dict[str, Any]], *, profiles: dict | None = None) -> list[dict[str, Any]]:
        cfg = self.ctl.agent.cfg
        model = cfg["model"]
        options = [{"id": "model", "name": "Model", "category": "model", "type": "select",
                    "currentValue": model, "options": [{"value": m, "name": entry["name"]}
                                                       for m, entry in models.items()]}]
        if profiles is None:
            profiles = self.profiles()
        current = cfg.get("connection_id") or "current"
        if len(profiles) > 1 and current in profiles:
            options.append({"id": "connection", "name": "Connection", "type": "select",
                            "currentValue": current, "options": [{"value": key, "name": item["name"]}
                                                                 for key, item in profiles.items()]})
        offered = models[model]["efforts"]
        if offered:
            options.append({"id": "reasoning_effort", "name": "Reasoning effort", "category": "thought_level",
                            "type": "select", "currentValue": session.fit_effort(cfg.get("reasoning_effort"), offered),
                            "options": [{"value": e, "name": display.effort_label(e, offered)} for e in offered]})
        return options

    def legacy_models(self, models: dict[str, dict[str, Any]]) -> dict[str, Any]:
        cfg = self.ctl.agent.cfg
        available = []
        for model, entry in models.items():
            efforts = entry["efforts"]
            meta: dict[str, Any] = {"supportsReasoningEffort": bool(efforts)}
            if efforts:
                meta["reasoningEffort"] = session.fit_effort(cfg.get("reasoning_effort"), efforts)
                meta["reasoningEfforts"] = [{"value": e, "label": display.effort_label(e, efforts)} for e in efforts]
            available.append({"modelId": model, "name": entry["name"], "_meta": meta})
        return {"currentModelId": cfg["model"], "availableModels": available}

    @staticmethod
    def profiles() -> dict:
        return connections.materialize(session.read_settings())["connections"]

    def choose(self, key: str, value: str) -> list[dict[str, Any]]:
        if self.active or self.ctl.locked_elsewhere():
            raise RpcError(-32000, "Finish the current prompt before changing model or effort.")
        if key == "connection":
            if value not in self.profiles():
                raise RpcError(-32602, "Unknown saved connection.")
            self.ctl.switch_connection(value)
            return self.options(self.models())
        models = self.models()
        cfg = self.ctl.agent.cfg
        choices = models if key == "model" else models[cfg["model"]]["efforts"]
        if value not in choices:
            raise RpcError(-32602, "That model or reasoning effort is not available in this session.")
        if value != cfg.get(key):
            if key == "model":
                self.ctl.set_model(value)
            else:
                self.ctl.configure(key, value, save_default=False)
        return self.options(models)

    def replay(self) -> None:
        for event in control.history(self.ctl.dir):
            kind = event["type"]
            if kind in ("user", "assistant", "thought"):
                self.text({"user": "user_message_chunk", "assistant": "agent_message_chunk",
                           "thought": "agent_thought_chunk"}[kind], event.get("text", ""))
                for name in event.get("pictures", []):
                    data, mime = self.ctl.image_file(str(self.ctl.dir / "images" / name))
                    self.update(sessionUpdate="user_message_chunk", content={"type": "image", "mimeType": mime,
                                                                            "data": base64.b64encode(data).decode()})
            elif kind == "tool":
                self.start_tool(event)
                self.tool_update(event.get("output", ""), "completed" if event.get("ok") else "failed")
                self.tool = None

    def close(self) -> None:
        self.cancel()
        self.ctl.close_background()
        self.ctl.suggestions.cancel()
        if self.ctl.tail:
            self.ctl.tail.set()
        if self.finished:
            self.finished.join(10)
        self.broker.close()
        self.ctl.listeners.remove(self.event)


class Server:
    def __init__(self, write: Callable[[dict], None], overrides: dict[str, Any] | None = None):
        self.write, self.overrides = write, overrides or {}
        self.initialized = False
        self.sessions: dict[str, Conversation] = {}
        self.pending: set[Any] = set()
        self.lock = threading.Lock()

    def finish(self, rid: Any, reply: dict[str, Any]) -> None:
        with self.lock:
            self.write({"jsonrpc": "2.0", "id": rid, **reply})
            self.pending.discard(rid)

    def receive(self, raw: bytes) -> None:
        try:
            msg = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self.write({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            return
        if (not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str)
                or ("id" in msg and type(msg["id"]) not in (int, str, type(None)))):
            self.write({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}})
            return
        method, rid = msg["method"], msg.get("id")
        notification = "id" not in msg
        if notification and method != "session/cancel":
            return
        if not notification:
            with self.lock:
                if rid in self.pending:
                    # Do not send a second response bearing the id of the still-running request.
                    self.write({"jsonrpc": "2.0", "id": None,
                                "error": {"code": -32600, "message": "Duplicate outstanding request id"}})
                    return
                self.pending.add(rid)
        try:
            params = msg.get("params", {})
            if not isinstance(params, dict):
                raise RpcError(-32602, "params must be an object.")
            result = self.dispatch(method, params, rid)
            if method == "session/prompt":
                return
            reply = {"result": result}
        except RpcError as exc:
            reply = {"error": {"code": exc.code, "message": exc.message}}
        except ValueError:
            reply = {"error": {"code": -32602, "message": "Invalid session or MCP configuration."}}
        except control.ControlError:
            reply = {"error": {"code": -32000, "message": "Session is busy or unavailable."}}
        except Exception:
            # Client MCP values and provider errors may carry secrets. Protocol diagnostics must not echo them.
            reply = {"error": {"code": -32603, "message": "Freehand could not complete the request."}}
        if not notification:
            self.finish(rid, reply)
            if method in ("session/new", "session/load") and "result" in reply:
                sid = result["sessionId"] if method == "session/new" else params["sessionId"]
                selected = result.get("_meta", {}).get("freehand/modelProfile")
                if selected and selected["used_fallback"]:
                    self.sessions[sid].text("agent_message_chunk", "Using fallback model: " + selected["target"]["model"])
                # A large skill catalog must not block the ACP message reader or cancellation.
                threading.Thread(target=self.sessions[sid].advertise_commands,
                                 name="freehand-commands", daemon=True).start()

    def dispatch(self, method: str, params: dict[str, Any], rid: Any) -> dict[str, Any]:
        if method == "initialize":
            if self.initialized:
                raise RpcError(-32600, "Already initialized.")
            if type(params.get("protocolVersion")) is not int or params["protocolVersion"] < 1:
                raise RpcError(-32602, "protocolVersion must be a positive integer.")
            if not isinstance(params.get("clientCapabilities", {}), dict):
                raise RpcError(-32602, "clientCapabilities must be an object.")
            self.initialized = True
            return {"protocolVersion": 1, "agentInfo": {"name": "freehand", "version": __version__},
                    "agentCapabilities": {"loadSession": True,
                                          "promptCapabilities": {"image": True, "embeddedContext": True},
                                          "mcpCapabilities": {"http": acp_mcp.supported(), "sse": False}},
                    "authMethods": []}
        if not self.initialized:
            raise RpcError(-32600, "Initialize the connection first.")
        if method in ("session/new", "session/load"):
            return self.open(params, load=method == "session/load")
        if method not in ("session/prompt", "session/cancel", "session/set_model", "session/set_config_option"):
            raise RpcError(-32601, "Method not found")
        sid = string(params, "sessionId")
        conv = self.sessions.get(sid)
        if conv is None:
            raise RpcError(-32602, "Unknown sessionId; create or load the session first.")
        if method == "session/cancel":
            conv.cancel()
        elif method == "session/set_config_option":
            key = string(params, "configId")
            if key not in ("model", "reasoning_effort", "connection") or params.get("type", "select") != "select":
                raise RpcError(-32602, "Unknown or unsupported config option.")
            return {"configOptions": conv.choose(key, string(params, "value"))}
        elif method == "session/set_model":
            options = conv.choose("model", string(params, "modelId"))
            conv.update(sessionUpdate="config_option_update", configOptions=options)
        else:
            conv.prompt(rid, params.get("prompt"), self.finish)
        return {}

    def open(self, params: dict[str, Any], *, load: bool) -> dict[str, Any]:
        if len(self.sessions) >= 64 and (not load or params.get("sessionId") not in self.sessions):
            raise RpcError(-32001, "Too many open sessions; start another ACP connection.")
        cwd = Path(string(params, "cwd"))
        if not cwd.is_absolute() or not cwd.is_dir():
            raise RpcError(-32602, "cwd must be an existing absolute directory.")
        cwd = cwd.resolve()
        specs = acp_mcp.validate(params.get("mcpServers"), cwd)
        if specs and not acp_mcp.supported():
            print("Freehand ACP: client-supplied MCP servers are unavailable on this platform.", file=sys.stderr)
            specs = {}
        if load:
            sid = string(params, "sessionId")
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", sid):
                raise RpcError(-32602, "Invalid sessionId.")
            directory = session.sessions_dir() / sid
            if directory.is_symlink() or not (directory / "config.json").is_file():
                raise RpcError(-32602, "Session not found.")
            config = json.loads((directory / "config.json").read_text(encoding="utf-8"))
            saved_cwd = Path(config["workdir"])
            if str(saved_cwd) != str(cwd) and saved_cwd.resolve() != cwd:
                raise RpcError(-32602, "cwd does not match the saved session directory.")
            old = self.sessions.get(sid)
            if old:
                if old.active:
                    raise RpcError(-32000, "Cannot load a session while a prompt is running.")
                old.close()
                del self.sessions[sid]
        else:
            from freehand import model_lab
            from freehand.workbench import WorkbenchError
            meta = params.get("_meta")
            task = meta.get("freehand/profileTask") if isinstance(meta, dict) else None
            overrides = dict(self.overrides)
            explicit = any(overrides.get(k) is not None for k in (*session.CONNECTION_SETTINGS, "connection_id"))
            try:
                choice = model_lab.selection(cwd, task, explicit=explicit)
            except WorkbenchError as exc:
                raise RpcError(-32602, str(exc)) from None
            if choice:
                overrides.update(model_lab.session_overrides(choice))
            directory = session.create(cwd, interactive=True, overrides=overrides)
        def prepare_catalog():
            settings = session.read_settings()
            discover = None
            if not load:
                # A saved session must pass the busy check before any provider request.
                with contextlib.suppress(OSError, ValueError):
                    created = json.loads((directory / "config.json").read_text(encoding="utf-8"))
                    if isinstance(created, dict):
                        discover = start_catalog(created, settings)
            return settings, discover

        broker = ctl = None
        try:
            # Profile and catalog reads on a Windows share need not wait for the ACP lease or agent startup.
            with ThreadPoolExecutor(max_workers=1, thread_name_prefix="freehand-acp-open") as pool:
                pending = pool.submit(prepare_catalog)
                broker = acp_mcp.Broker(directory, specs)
                ctl = control.Controller(directory, cwd)
                if ctl.locked_elsewhere():
                    raise RpcError(-32000, "Session is running in another Freehand process.")
                settings, discover = pending.result()
            if load:
                discover = start_catalog(dict(ctl.agent.cfg), settings)
            profiles = connections.materialize(settings)["connections"]
            known = acp_mcp.servers(settings, directory)
            names = [name for name, spec in known.items() if not spec.get("_acp_removed")]
            ctl.mcp_names = names
            if load and not ctl.fresh:
                ctl.mcp_refresh = ("<context>\nMCP connections have been refreshed for this session. "
                                   "The current server list replaces the earlier list.\n"
                                   + (mcp.note(names, session.own_command() + " mcp") if names else "No MCP servers.")
                                   + "\n</context>")
            conv = Conversation(ctl, broker, self.write)
            if load:
                conv.replay()
            listed = conv.models(settings=settings, discover=discover)
            setup = {"configOptions": conv.options(listed, profiles=profiles), "models": conv.legacy_models(listed)}
            if not load and choice:
                setup["_meta"] = {"freehand/modelProfile": model_lab.public_choice(choice)}
            self.sessions[directory.name] = conv
        except Exception:
            if ctl is not None:
                ctl.close_background()
                ctl.suggestions.cancel()
            if broker is not None:
                broker.close()
            raise
        return setup if load else {"sessionId": directory.name, **setup}

    def close(self) -> None:
        for conv in self.sessions.values():
            conv.cancel()
        for conv in self.sessions.values():
            conv.close()


class Stdio:
    """Bounded output: memory stays bounded however slowly the client reads, and a client that stops reading holds up a
    sender (and with it a cancellation) for at most STALL_S, after which it counts as gone."""
    STALL_S = 5                      # how long the client may leave one message unread before it counts as gone

    def __init__(self):
        self.queue: queue.Queue[bytes] = queue.Queue(maxsize=128)
        self.stopped = threading.Event()
        self.done = threading.Event()
        self.deadline = float("inf")
        self.thread = threading.Thread(target=self.write, name="freehand-acp-stdout", daemon=True)
        self.thread.start()

    def disconnected(self) -> bool:
        if time.monotonic() > self.deadline:
            self.stopped.set()
        return self.stopped.is_set()

    def send(self, msg: dict[str, Any]) -> None:
        if self.stopped.is_set():
            return
        data = (json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8")
        # A burst, such as the replay of a long session on session/load, outruns the writer even while the client
        # reads: wait for room. write() decides when the client has stopped reading, and sets stopped then.
        while not self.disconnected():
            with contextlib.suppress(queue.Full):
                self.queue.put(data, timeout=.1)
                return

    def write(self) -> None:
        fd = sys.stdout.fileno()
        try:
            if os.name != "nt":
                os.set_blocking(fd, False)
            while not self.stopped.is_set():
                try:
                    data = memoryview(self.queue.get(timeout=.1))
                except queue.Empty:
                    if self.done.is_set():
                        return
                    continue
                self.deadline = time.monotonic() + self.STALL_S
                while data and not self.disconnected():
                    if os.name == "nt" or select.select([], [fd], [], .1)[1]:
                        try:
                            data = data[os.write(fd, data):]
                        except BlockingIOError:
                            continue
                self.deadline = float("inf")
        except OSError:
            pass
        finally:
            self.stopped.set()                 # however the writer ends, no sender is left waiting for room


def input_chunks(wire: Stdio):
    fd = sys.stdin.fileno()
    if os.name != "nt":
        while not wire.disconnected():
            if select.select([fd], [], [], .1)[0]:
                chunk = os.read(fd, 65536)
                if not chunk:
                    return
                yield chunk
        return

    import ctypes
    import msvcrt

    # Windows select only handles sockets. Keep the blocking pipe reads off the protocol thread, and give
    # provider and tool subprocesses NUL as stdin so they cannot consume an ACP frame.
    pipe = os.dup(fd)
    msvcrt.setmode(pipe, os.O_BINARY)
    with open(os.devnull, "rb") as null:
        os.dup2(null.fileno(), fd)
    set_std_handle = ctypes.windll.kernel32.SetStdHandle
    set_std_handle.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
    if not set_std_handle(-10, msvcrt.get_osfhandle(fd)):
        os.close(pipe)
        raise ctypes.WinError()
    chunks: queue.Queue[bytes] = queue.Queue(maxsize=2)

    def read() -> None:
        try:
            while not wire.stopped.is_set():
                try:
                    chunk = os.read(pipe, 65536)
                except OSError:
                    chunk = b""
                while not wire.stopped.is_set():
                    try:
                        chunks.put(chunk, timeout=.1)
                        break
                    except queue.Full:
                        continue
                if not chunk:
                    return
        finally:
            os.close(pipe)

    threading.Thread(target=read, name="freehand-acp-stdin", daemon=True).start()
    while not wire.disconnected():
        with contextlib.suppress(queue.Empty):
            chunk = chunks.get(timeout=.1)
            if not chunk:
                return
            yield chunk


def run(overrides: dict[str, Any] | None = None) -> int:
    if os.name == "nt":
        import msvcrt

        msvcrt.setmode(sys.stdout.fileno(), os.O_BINARY)
    wire = Stdio()
    server = Server(wire.send, overrides)
    buffer = b""
    previous = signal.getsignal(signal.SIGTERM)

    def stop(*_: Any) -> None:
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    try:
        for chunk in input_chunks(wire):
            buffer += chunk
            while b"\n" in buffer:
                raw, buffer = buffer.split(b"\n", 1)
                if len(raw) > MAX_BYTES:
                    raise RpcError(-32600, "ACP message exceeds 16 MiB.")
                server.receive(raw)
            if len(buffer) > MAX_BYTES:
                raise RpcError(-32600, "ACP message exceeds 16 MiB.")
    except RpcError as exc:
        wire.send({"jsonrpc": "2.0", "id": None, "error": {"code": exc.code, "message": exc.message}})
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    finally:
        with contextlib.suppress(KeyboardInterrupt):
            server.close()
        wire.done.set()
        if not wire.stopped.is_set():
            wire.thread.join(6)
        signal.signal(signal.SIGTERM, previous)
    return 0
