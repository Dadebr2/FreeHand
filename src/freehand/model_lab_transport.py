"""Bounded OpenAI-compatible calls that cannot enter the conversation or execute tools."""
from __future__ import annotations

import json
from queue import Empty, Queue
import threading
from time import monotonic
import urllib.error
import urllib.parse
import urllib.request

from freehand import providercatalog
from freehand.runtime import auth, providers
from freehand.runtime.agent import base_model, plan_signs

DEADLINE_S = 15.0
MAX_BYTES = 512 * 1024
MAX_OUTPUT = 256
_slots = threading.BoundedSemaphore(8)


def _payload(cfg: dict, prompt: str) -> tuple[str, dict] | None:
    provider = cfg.get("provider")
    model = providers.deployment(cfg["model"], cfg.get("accounts"))
    effort = cfg.get("reasoning_effort") if cfg.get("catalog_efforts") != [] else None
    # Never inherit instructions, arbitrary request overrides, tools, history, or sandbox access.
    body = {"model": model, "stream": False, "store": False}
    cap = cfg.get("max_output_tokens")
    limit = min(MAX_OUTPUT, cap) if type(cap) is int and cap > 0 else MAX_OUTPUT
    if provider == providers.RESPONSES:
        items = [{"role": "user", "content": [{"type": "input_text", "text": prompt}]}]
        return "/responses", {**body, "input": items, "max_output_tokens": limit,
                              **({"reasoning": {"effort": effort}} if effort else {})}
    if provider == providers.CHAT:
        base = cfg.get("api_base") or providers.get(provider).api_base
        host = urllib.parse.urlsplit(base).hostname or ""
        slug = base_model(cfg["model"])
        key = "max_completion_tokens" if slug.startswith(("o1", "o3", "o4", "gpt-5", "gpt-6")) else "max_tokens"
        return "/chat/completions", {**body, "messages": [{"role": "user", "content": prompt}], key: limit,
                                     **providers._chat_effort(effort, host, slug)}
    return None


def _exchange(cfg: dict, prompt: str, timeout: float) -> dict:
    base = cfg.get("api_base")
    if not isinstance(base, str) or cfg.get("auth") not in (None, "auto", "api_key", "none") or plan_signs(cfg):
        return {"status": "unsupported"}
    if not providercatalog.valid_address(base):
        return {"status": "unsupported"}
    wire = _payload(cfg, prompt)
    if wire is None:
        return {"status": "unsupported"}
    suffix, body = wire
    headers = {"Accept": "application/json", "Content-Type": "application/json", "User-Agent": auth.USER_AGENT}
    if cfg.get("auth") != "none":
        token = providers.api_key(cfg.get("api_key_env"))
        if not token:
            return {"status": "credentials"}
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(base.rstrip("/") + suffix, json.dumps(body).encode("utf-8"), headers)
    try:
        with providercatalog.opener_for(base).open(request, timeout=timeout) as response:
            raw = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        status = "http_error"
        with exc:
            if exc.code in (404, 410):
                try:
                    err = json.loads(exc.read(8193)).get("error", {})
                    if err.get("code") in ("model_not_found", "model_decommissioned"):
                        status = "model_not_found"
                except (ValueError, AttributeError, RecursionError):
                    pass
        return {"status": status, "http_status": exc.code}
    if len(raw) > MAX_BYTES:
        return {"status": "response_too_large"}
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return {"status": "invalid_response"}
    return _result(data, suffix == "/responses")


def token_count(value: object) -> int | None:
    return value if type(value) is int and 0 <= value <= 1_000_000_000 else None


def _result(data: object, responses: bool) -> dict:
    if not isinstance(data, dict) or data.get("error") or data.get("status") in ("failed", "cancelled"):
        return {"status": "invalid_response"}
    text = []
    if responses:
        for item in data.get("output") or []:
            if isinstance(item, dict) and item.get("type") == "message" and item.get("role") == "assistant":
                for part in item.get("content") or []:
                    if (isinstance(part, dict) and part.get("type") == "output_text"
                            and isinstance(part.get("text"), str)):
                        text.append(part["text"])
    else:
        for choice in (data.get("choices") or [])[:1]:
            message = choice.get("message") if isinstance(choice, dict) else None
            if isinstance(message, dict) and isinstance(message.get("content"), str):
                text.append(message["content"])
    output = "\n".join(text).encode("utf-8", errors="replace").decode("utf-8").strip()
    raw = data.get("usage")
    raw = raw if isinstance(raw, dict) else {}
    known = {
        "input_tokens": token_count(raw.get("input_tokens" if responses else "prompt_tokens")),
        "output_tokens": token_count(raw.get("output_tokens" if responses else "completion_tokens")),
    }
    name = data.get("model")
    if not isinstance(name, str) or len(name) > 512 or not name or not all(c.isprintable() for c in name):
        name = None
    return {"status": "ok" if output else "no_output", "text": output[:6000], "reported_model": name,
            "truncated": len(output) > 6000 or data.get("status") == "incomplete", **known}


def run_requests(targets: list[tuple[dict, dict]], prompt: str, *, show_text: bool) -> list[dict]:
    """Run all candidates concurrently with one wall-clock deadline and no queue across requests.

    Platform DNS or a trickling peer can keep a daemon alive past the deadline; its slot remains held until it exits.
    A timed-out HTTP request may already have reached the gateway. It is neither repeated nor failed over.
    """
    stop = monotonic() + DEADLINE_S
    results: Queue = Queue()
    items = [{"target": ref, "status": "busy", "latency_ms": None,
              "context_window": token_count(cfg.get("context_window"))} for ref, cfg in targets]

    def worker(index: int, cfg: dict) -> None:
        start = monotonic()
        try:
            outcome = _exchange(cfg, prompt, max(0.001, stop - start)) if start < stop else {"status": "timeout"}
        except (TimeoutError, urllib.error.URLError) as exc:
            timed_out = isinstance(getattr(exc, "reason", exc), TimeoutError)
            outcome = {"status": "timeout" if timed_out else "unreachable"}
        except OSError:
            outcome = {"status": "unreachable"}
        except Exception:  # Provider and transport exceptions may contain private response or request data.
            outcome = {"status": "invalid_response"}
        finally:
            _slots.release()
        finish = monotonic()
        if not show_text:
            outcome.pop("text", None)
        outcome["latency_ms"] = round((finish - start) * 1000) if finish <= stop else None
        results.put((index, finish, outcome))

    pending = 0
    for index, (_, cfg) in enumerate(targets):
        if not _slots.acquire(blocking=False):
            continue
        try:
            threading.Thread(target=worker, args=(index, cfg), daemon=True).start()
        except RuntimeError:
            _slots.release()
            continue
        items[index]["status"] = "timeout"
        pending += 1
    for _ in range(pending):
        try:
            index, finish, outcome = results.get(timeout=max(0.0, stop - monotonic()))
        except Empty:
            break
        if finish <= stop:
            items[index].update(outcome)
    return items
