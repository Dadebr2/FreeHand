"""One private inference using the selected Chat or Responses model and a fresh request body."""
from __future__ import annotations

import http.client
import ipaddress
import json
import ssl
import threading
from queue import Empty, Queue
from time import monotonic
from types import SimpleNamespace
from urllib.parse import urlsplit

from freehand import browser
from freehand.browser_transport import _Wire, remaining
from freehand.runtime import catalogprovider, providers

MODEL_SECONDS = 45.0
MAX_RESPONSE = 1024 * 1024
_SLOTS = threading.BoundedSemaphore(4)
_SUPPORTED = {providers.CHAT, providers.RESPONSES}


class ModelError(ValueError):
    """Do not surface provider error bodies or locally configured URLs."""


def _endpoint(base: str, suffix: str) -> tuple:
    parts = urlsplit(base)
    if not parts.hostname or parts.username is not None or parts.query or parts.fragment:
        raise ModelError("The selected model endpoint is invalid for research.")
    if parts.scheme == "http":
        try:
            local = ipaddress.ip_address(parts.hostname).is_loopback
        except ValueError:
            local = parts.hostname == "localhost"
        if not local:
            raise ModelError("Research requires HTTPS or a loopback HTTP model endpoint.")
    elif parts.scheme != "https":
        raise ModelError("Research requires HTTPS or a loopback HTTP model endpoint.")
    path = parts.path.rstrip("/") + suffix
    if path.startswith("//"):
        raise ModelError("The selected model endpoint is invalid for research.")
    return parts, path


def _exchange(parts, path: str, body: dict, token: str | None, deadline: float, stop) -> tuple[bool, bytes]:
    headers = {"Content-Type": "application/json", "Accept-Encoding": "identity", "Connection": "close",
               "User-Agent": "FreeHand-Research/0.6"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    timeout = min(20, remaining(deadline))
    if parts.scheme == "https":
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.load_default_certs()
        conn = http.client.HTTPSConnection(parts.hostname, parts.port, timeout=timeout, context=context)
    else:
        conn = http.client.HTTPConnection(parts.hostname, parts.port, timeout=timeout)
    try:
        conn.connect()
        if stop.is_set():
            raise ModelError("Research stopped.")
        conn.sock.settimeout(remaining(deadline))
        conn.request("POST", path, json.dumps(body).encode("utf-8"), headers)
        with http.client.HTTPResponse(_Wire(conn.sock, deadline)) as response:
            response.begin()
            # The configured endpoint gets the only POST; a redirect never carries evidence or credentials.
            if response.status != 200:
                raise ModelError(f"The selected model returned HTTP {response.status}.")
            if (response.getheader("Content-Encoding") or "identity").lower() != "identity":
                raise ModelError("The model returned an unsupported compressed response.")
            raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise ModelError("The model response exceeded the byte limit.")
            return "text/event-stream" in (response.getheader("Content-Type") or "").lower(), raw
    finally:
        conn.close()


def _chat_stream(provider, lines, request) -> dict:
    finish, usage = None, {}
    for _, data in providers.iter_sse(lines):
        if data.strip() == "[DONE]":
            break
        try:
            chunk = json.loads(data)
        except json.JSONDecodeError:
            continue
        usage = chunk.get("usage") or usage
        for choice in chunk.get("choices") or []:
            finish = choice.get("finish_reason") or finish
    try:
        reply = provider.read_stream(lines, request)
    except providers.StreamInterrupted:
        # An interrupted stream can still have reported billable tokens.
        reply = {"usage": provider.usage(usage), "status": "incomplete"}
    if finish != "stop" and reply.get("status") == "completed":
        reply["status"] = "incomplete"
    return reply


def _infer(credentials, config: dict, name: str, system: str, data: str, deadline: float, stop) -> dict:
    provider = catalogprovider.get(name)
    cap = config.get("max_output_tokens")
    cfg = {key: config[key] for key in ("model", "api_base", "accounts", "reasoning_effort", "catalog_efforts")
           if key in config}
    cfg.update(stream=False, prompt_cache_key=False, max_output_tokens=min(4000, cap)
               if type(cap) is int and cap > 0 else 4000)
    if stop.is_set():
        raise ModelError("Research stopped.")
    token, kind = credentials()
    items = [provider.user([{"type": "input_text", "text": data}])]
    request = SimpleNamespace(cfg=cfg, items=items, tools=[], prompt=system, _on_stream=lambda *_: None,
                              handle_refusal=lambda *_: None)
    if name == providers.RESPONSES:
        suffix, payload = "/responses", provider.body(request, kind == "chatgpt")
    else:
        suffix, payload = "/chat/completions", provider.body(request)
    parts, path = _endpoint(str(cfg.get("api_base") or provider.api_base), suffix)
    sse, raw = _exchange(parts, path, payload, token, deadline, stop)
    if sse:
        lines = raw.splitlines(keepends=True)
        return providers.read_stream(lines) if name == providers.RESPONSES else _chat_stream(provider, lines, request)
    reply = json.loads(raw)
    if not isinstance(reply, dict):
        raise ModelError("The selected model did not return a complete text answer.")
    if name == providers.CHAT:
        choice = (reply.get("choices") or [{}])[0]
        finish = choice.get("finish_reason")
        reply = provider.from_json(reply)
        if finish != "stop" and reply["status"] == "completed":
            reply["status"] = "incomplete"
    return reply


def sync_usage(agent) -> None:
    """Refresh accounting under the session lock after sync, even when the transcript did not change."""
    try:
        saved = json.loads((agent.state_dir / "meta.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return
    if not isinstance(saved, dict):
        raise ValueError("Invalid session usage.")
    agent.refresh_usage(saved)


def _account(agent, reply: dict) -> None:
    usage = reply.get("usage")
    if usage is not None:
        try:
            cached = usage.get("input_tokens_details") or {}
            generated = usage.get("output_tokens_details") or {}
            counts = (usage.get("input_tokens"), usage.get("output_tokens"), cached.get("cached_tokens"),
                      cached.get("cache_write_tokens"), generated.get("reasoning_tokens"))
            cost = usage.get("cost_usd")
            if (any(n is not None and (type(n) is not int or n < 0) for n in counts)
                    or (cost is not None and (type(cost) not in (int, float) or not 0 <= cost < float("inf")))):
                raise ValueError
        except (AttributeError, ValueError):
            raise ModelError("The selected model returned invalid usage; charges could not be recorded.") from None
    # These tokens describe the isolated request, so keep the conversation's context and trace reference.
    last_context, context_est, request = agent.meta["last_context_tokens"], agent.context_est, agent._req
    status = reply.get("status")
    agent._req = None
    try:
        agent.account({"usage": usage, "model": agent.cfg.get("model"),
                       "status": status if status in ("completed", "incomplete", "failed", "cancelled") else None},
                      purpose="research")
    finally:
        agent.meta["last_context_tokens"], agent.context_est, agent._req = last_context, context_est, request
    agent.save_meta()


def _answer(name: str, reply: dict) -> str:
    if reply.get("refusal") or reply.get("status") != "completed":
        raise ModelError("The selected model did not return a complete text answer.")
    try:
        _, calls, answer = catalogprovider.get(name).digest(reply, False)
    except (ValueError, TypeError, AttributeError):
        raise ModelError("The selected model did not return a complete text answer.") from None
    if calls or not isinstance(answer, str) or not answer or len(answer) > 16_000:
        raise ModelError("The selected model did not return a complete text answer.")
    return answer


def synthesize(ctl, system: str, data: str) -> str:
    agent = ctl.agent
    name = agent.provider.name
    if name not in _SUPPORTED:
        raise ModelError("Research synthesis requires a Chat Completions or Responses model.")
    if browser.stopping(ctl):
        raise ModelError("Research stopped.")
    try:
        sync_usage(agent)
    except (OSError, ValueError, TypeError):
        raise ModelError("Could not read session usage; no model call was made.") from None
    limit = agent.cfg.get("max_cost_usd")
    if limit and agent.meta["cost_usd"] >= float(limit):
        raise ModelError("Research reached the session cost limit; no model call was made.")
    if not _SLOTS.acquire(blocking=False):
        raise ModelError("Research synthesis is busy. Try again shortly.")
    deadline = monotonic() + MODEL_SECONDS
    config, credentials = dict(agent.cfg), agent.credentials
    result: Queue = Queue(maxsize=1)
    stop = threading.Event()

    def worker() -> None:
        try:
            result.put((True, _infer(credentials, config, name, system, data, deadline, stop)))
        except ModelError as exc:
            result.put((False, str(exc)))
        except Exception:
            result.put((False, "Could not complete research with the selected model."))
        finally:
            _SLOTS.release()

    try:
        threading.Thread(target=worker, daemon=True).start()
    except RuntimeError:
        _SLOTS.release()
        raise ModelError("Could not start research synthesis.") from None
    try:
        while True:
            seconds = deadline - monotonic()
            try:
                ok, value = result.get(timeout=max(0, min(seconds, 0.2)))
            except Empty:
                if browser.stopping(ctl):
                    raise ModelError("Research stopped.") from None
                if seconds <= 0:
                    raise ModelError("Research synthesis timed out.") from None
                continue
            if ok:
                _account(agent, value)
                if browser.stopping(ctl):
                    raise ModelError("Research stopped.")
                return _answer(name, value)
            raise ModelError(value)
    finally:
        stop.set()
