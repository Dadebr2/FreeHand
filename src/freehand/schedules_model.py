"""Bound HTTP model dispatch for /automate. No foreground session, extension, command, or shell is loaded."""
import asyncio
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Callable
from urllib.parse import urlsplit
import zlib

from freehand import session
from freehand.runtime import providers
from freehand.schedules import Binding, BindingChanged, Run, Schedules, TOOL
from freehand.schedules_time import iso, zone

LIMIT_TOKENS = 1024
MAX_BYTES = 256 * 1024
REQUEST_DEADLINE = 60
SYSTEM = ("Complete this single scheduled task using the prompt and any explicitly offered capability. "
          "Return plain text.")
ENCODINGS = {"gzip": 16 + zlib.MAX_WBITS, "deflate": zlib.MAX_WBITS}
ROUTES = {providers.CHAT: "/chat/completions", providers.RESPONSES: "/responses", providers.ANTHROPIC: "/v1/messages"}


@dataclass(frozen=True)
class Target:
    binding: Binding
    url: str
    key: str | None = field(repr=False)


def _identity(data: Any) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def profile_target(cwd: Path) -> Target:
    """Resolve fresh profile defaults. Never fall back to the active conversation or another credential."""
    if not cwd.is_dir() or cwd.resolve(strict=True) != cwd:
        raise BindingChanged("The approved folder moved or is unavailable.")
    before = session.read_settings()
    project = session.project_key(cwd)
    if session.trust(cwd) is not True:
        raise BindingChanged("Set explicit trust for this project before scheduling model tasks.")
    cfg = session.new_config(cwd, interactive=False)
    provider = cfg.get("provider")
    if provider not in ROUTES:
        raise BindingChanged("Choose a supported HTTP model provider for schedules.")
    mode = cfg.get("auth")
    if mode not in ("api_key", "none"):
        raise BindingChanged("Schedules require explicit auth: api_key or none. Sign-in and auto are unsupported.")
    api = providers.get(provider)
    base = str(cfg.get("api_base") or api.api_base).rstrip("/")
    parts = urlsplit(base)
    host = parts.hostname or ""
    if ((parts.scheme != "https" and not (parts.scheme == "http" and host in ("localhost", "127.0.0.1", "::1")))
            or not host or parts.username is not None or parts.password is not None or "?" in base or "#" in base
            or any(c.isspace() or ord(c) < 32 for c in base) or "\\" in base):
        raise BindingChanged("Use an HTTPS model connection or HTTP loopback, without embedded credentials.")
    # Validate the port and restrict Anthropic to a normal API base (the SDK normally adds /v1).
    _ = parts.port
    if provider == providers.ANTHROPIC and base.endswith("/v1"):
        base = base[:-3]
    url = base + ROUTES[provider]
    model = providers.deployment(cfg.get("model") or "", cfg.get("accounts"))
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/@+-]{0,255}", model):
        raise BindingChanged("Choose a supported model in the profile connection.")
    key = providers.api_key(providers.key_env(cfg, api)) if mode == "api_key" else None
    if mode == "api_key" and not key:
        raise BindingChanged("An API key is required for this schedule connection.")
    if cfg.get("request_extra"):
        raise BindingChanged("Remove custom request fields from the schedule connection.")
    if project != session.project_key(cwd) or before != session.read_settings():
        raise BindingChanged("Profile settings changed while resolving the connection.")
    # Keep the full settings snapshot only for the coherence check above. The deployed model includes its account.
    origin = f"{parts.scheme}://{parts.netloc}"
    revision = _identity([3, str(cwd), project, provider, model, url, mode, key])
    binding = Binding(provider, model, origin, revision, auth_kind=mode)
    return Target(binding, url, key)


async def _http(url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
    import httpx2 as httpx

    # No retries, redirects, proxy environment, streaming model events, or user-supplied body overrides.
    async with httpx.AsyncClient(trust_env=False, follow_redirects=False) as client:
        async with client.stream("POST", url, headers=headers, json=body) as response:
            response.raise_for_status()
            raw = bytearray()
            encoding = response.headers.get("Content-Encoding", "identity").strip().lower()
            if encoding != "identity" and encoding not in ENCODINGS:
                raise ValueError("Unsupported model response encoding")
            decoder = zlib.decompressobj(ENCODINGS[encoding]) if encoding in ENCODINGS else None
            encoded_size = 0
            async for chunk in response.aiter_raw():
                encoded_size += len(chunk)
                if encoded_size > MAX_BYTES:
                    raise ValueError("Scheduled model response is too large")
                if decoder is not None:
                    try:
                        chunk = decoder.decompress(chunk, MAX_BYTES - len(raw) + 1)
                    except zlib.error:
                        raise ValueError("Invalid compressed model response") from None
                    if len(raw) + len(chunk) > MAX_BYTES:
                        raise ValueError("Scheduled model response is too large")
                    if decoder.unused_data:
                        raise ValueError("Invalid compressed model response")
                raw.extend(chunk)
            if decoder is not None and not decoder.eof:
                raise ValueError("Incomplete compressed model response")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Invalid model response")
    return data


def post_json(url: str, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
    return asyncio.run(asyncio.wait_for(_http(url, headers, body), timeout=REQUEST_DEADLINE))


class ModelDispatch:
    def __init__(self, target: Callable[[Path], Target] = profile_target,
                 post: Callable[..., dict[str, Any]] = post_json) -> None:
        self.target, self.post = target, post

    def resolve(self, cwd: Path) -> Binding:
        return self.target(cwd).binding

    def _request(self, run: Run, body: dict[str, Any]) -> dict[str, Any]:
        try:
            current = self.target(run.cwd)
        except Exception:
            raise BindingChanged("Trust or connection could not be checked before the model request.") from None
        if current.binding != run.binding:
            raise BindingChanged("Connection settings changed before the model request.")
        headers = {"Accept": "application/json", "Accept-Encoding": "identity"}
        if run.binding.provider == providers.ANTHROPIC:
            headers["anthropic-version"] = "2023-06-01"
            if current.key:
                headers["x-api-key"] = current.key
        elif current.key:
            headers["Authorization"] = f"Bearer {current.key}"
        return self.post(current.url, headers, body)

    def __call__(self, run: Run) -> str:
        if run.tools not in ((), (TOOL,)) or run.binding.provider not in ROUTES:
            raise BindingChanged("The approved schedule capabilities are not supported.")
        name = run.binding.provider
        provider = providers.get(name)
        spec = {"name": TOOL, "description": "Get the approved scheduled time for this occurrence.",
                "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}
        is_responses = name == providers.RESPONSES
        key = "input" if is_responses else "messages"
        items = [provider.user([{"type": "input_text", "text": run.prompt}])]
        body: dict[str, Any] = {"model": run.binding.model, key: items, "stream": False}
        if is_responses:
            body.update(instructions=SYSTEM, max_output_tokens=LIMIT_TOKENS, store=False)
            if run.tools:
                body.update(include=["reasoning.encrypted_content"], parallel_tool_calls=False)
            tools = [{"type": "function", **spec}]
        elif name == providers.ANTHROPIC:
            body.update(system=SYSTEM, max_tokens=LIMIT_TOKENS)
            tools = [{"name": TOOL, "description": spec["description"], "input_schema": spec["parameters"]}]
        else:
            items.insert(0, {"role": "system", "content": SYSTEM})
            slug = run.binding.model.lower().rsplit("/", 1)[-1]
            limit = "max_completion_tokens" if slug.startswith(("o1", "o3", "o4", "gpt-5", "gpt-6")) else "max_tokens"
            body[limit] = LIMIT_TOKENS
            tools = [{"type": "function", "function": spec}]
        if run.tools:
            body["tools"] = tools
        kept, calls, reply = self._digest(name, provider, self._request(run, body))
        if not calls:
            return reply
        if not run.tools or len(calls) != 1:
            raise ValueError("Unapproved tool use in scheduled reply")
        call = calls[0]
        if (call.get("name") != TOOL or not isinstance(call.get("call_id"), str)
                or not call["call_id"] or call.get("invalid")
                or json.loads(call.get("arguments") or "{}") != {}):
            raise ValueError("The only approved tool takes no arguments")
        result = json.dumps({"scheduled_utc": iso(run.due), "zone": run.zone_name,
                             "scheduled_local": iso(run.due, zone(run.zone_name))})
        body = {**body, key: [*items, *kept, provider.tool_result(call["call_id"], result)]}
        # Keep the declaration so providers can validate their tool history, but disable further calls.
        body["tool_choice"] = {"type": "none"} if name == providers.ANTHROPIC else "none"
        _, calls, reply = self._digest(name, provider, self._request(run, body))
        if calls:
            raise ValueError("Scheduled tool budget exceeded")
        return reply

    @staticmethod
    def _digest(name: str, provider: Any, data: dict[str, Any]) -> tuple[list, list, str]:
        if name == providers.CHAT:
            # The adapter alone treats a missing finish_reason as completed.
            choices = data.get("choices")
            if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
                raise ValueError("Scheduled response did not complete")
            choice = choices[0]
            message = choice.get("message")
            if not isinstance(message, dict) or choice.get("finish_reason") != (
                    "tool_calls" if message.get("tool_calls") else "stop"):
                raise ValueError("Scheduled response did not complete")
            data = provider.from_json(data)
            if data.get("status") != "completed" or data.get("refusal"):
                raise ValueError("Scheduled response did not complete")
        elif name == providers.RESPONSES:
            if data.get("status") != "completed":
                raise ValueError("Scheduled response did not complete")
            for item in data.get("output", []):
                if item.get("type") not in ("message", "function_call", "reasoning"):
                    raise ValueError("Unapproved output type in scheduled reply")
                if item["type"] == "message" and (item.get("role") != "assistant" or any(
                        part.get("type") != "output_text" for part in item.get("content", []))):
                    raise ValueError("Scheduled model did not return plain text")
        else:
            if data.get("stop_reason") not in ("end_turn", "stop_sequence", "tool_use"):
                raise ValueError("Scheduled response did not complete")
            data = {**data, "output": data.get("content", [])}
            if any(block.get("type") not in ("text", "tool_use") for block in data["output"]):
                raise ValueError("Unapproved output type in scheduled reply")
        kept, calls, reply = provider.digest(data, name == providers.RESPONSES)
        if name == providers.RESPONSES:
            kept = [{k: v for k, v in item.items() if k != "id" or item.get("type") == "reasoning"}
                    for item in kept]
        return kept, calls, reply


def for_profile(profile: Path) -> Schedules:
    """Configure the service without starting a loop, making a request, or writing any schedule."""
    profile = profile.resolve()

    def current_profile() -> Path:
        return Path(os.environ.get("FREEHAND_HOME") or (Path.home() / ".freehand")).resolve()

    def resolve(cwd: Path) -> Target:
        if current_profile() != profile:
            raise BindingChanged("The FreeHand profile changed.")
        target = profile_target(cwd)
        if current_profile() != profile:
            raise BindingChanged("The FreeHand profile changed.")
        return target

    model = ModelDispatch(resolve)
    return Schedules(profile, model.resolve, model, require_session=True)
