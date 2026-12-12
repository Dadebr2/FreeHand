"""Last successful model discovery for each OpenAI-compatible connection."""
from __future__ import annotations

import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from freehand import modelmetadata
from freehand.runtime import auth, osutil, providers

TTL_S = 60
TIMEOUT_S = 15
MAX_BYTES = 8 * 1024 * 1024


def endpoint(config: dict[str, Any]) -> tuple[str, str, str] | None:
    """The catalog and credentials of the connection, independent of the current gateway model's route."""
    mode = str(config.get("auth") or "auto")
    gateway = config.get("gateway") or {}
    if gateway:
        base, env, mode = gateway.get("api_base"), gateway.get("api_key_env"), "api_key"
    else:
        provider = config.get("provider") or providers.RESPONSES
        if provider not in (providers.RESPONSES, providers.CHAT) or mode not in ("auto", "none", "api_key"):
            return None
        base, env = config.get("api_base"), config.get("api_key_env")
    if not isinstance(base, str) or not valid_address(base):
        return None
    if urllib.parse.urlsplit(base).hostname in ("api.openai.com", "chatgpt.com"):
        return None
    return base.rstrip("/"), str(env or "") if mode != "none" else "", mode


def valid_address(base: str) -> bool:
    if any(ord(ch) < 33 or ord(ch) == 127 for ch in base):
        return False
    try:
        url = urllib.parse.urlsplit(base)
        _ = url.port
    except ValueError:
        return False
    return bool(url.scheme in ("http", "https") and url.hostname and url.username is None
                and not url.query and not url.fragment and not any(ch in base for ch in "?#\\"))


def _path(config: dict[str, Any], target: tuple[str, str, str]) -> Path:
    key = (config.get("connection_id") or "current", target)
    digest = hashlib.sha256(json.dumps(key).encode("utf-8")).hexdigest()
    return auth.home() / "provider-catalogs" / f"{digest}.json"


def _rows(data: Any, *, cached: bool = False) -> dict[str, dict[str, Any]]:
    rows = (data.get("data", data.get("models")) if isinstance(data, dict) else None)
    if not isinstance(rows, list):
        raise ValueError("Expected a model list")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or row.get("visibility", "list") != "list":
            continue
        model = row.get("id") or row.get("slug")
        if not isinstance(model, str) or not model.strip() or len(model) > 512:
            continue
        label = row.get("name") or row.get("display_name")
        result[model] = {"id": model, "name": label[:512] if isinstance(label, str) else model,
                         **modelmetadata.advertised(row)}
    if rows and not result and not cached and not all(
            isinstance(row, dict) and row.get("visibility", "list") != "list" for row in rows):
        raise ValueError("No valid model IDs")
    if any("efforts" in row for row in result.values()):
        for row in result.values():
            row.setdefault("efforts", [])
    return result


def _snapshot(path: Path) -> tuple[float, dict[str, dict[str, Any]]] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return float(data["fetched"]), _rows(data, cached=True)
    except (OSError, ValueError, KeyError, TypeError):
        return None


def cached_models(config: dict[str, Any]) -> dict[str, dict[str, Any]] | None:
    target = endpoint(config)
    snapshot = _snapshot(_path(config, target)) if target else None
    return snapshot[1] if snapshot else None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> None:
        # The configured bearer token must not follow the catalog to another URL.
        return None


def opener_for(base: str) -> urllib.request.OpenerDirector:
    # Windows system proxies can intercept loopback requests to local model servers.
    local = urllib.parse.urlsplit(base).hostname in ("localhost", "127.0.0.1", "::1")
    proxy = urllib.request.ProxyHandler({}) if local else urllib.request.ProxyHandler()
    return urllib.request.build_opener(proxy, _NoRedirect())


def _fetch(target: tuple[str, str, str]) -> dict[str, dict[str, Any]]:
    base, env, mode = target
    headers = {"Accept": "application/json", "User-Agent": auth.USER_AGENT}
    if mode != "none" and (token := providers.api_key(env)):
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(base + "/models", headers=headers)
    with opener_for(base).open(request, timeout=TIMEOUT_S) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Model list is too large")
    return _rows(json.loads(raw))


def discover(config: dict[str, Any], *, refresh: bool = False) -> tuple[dict[str, dict[str, Any]], str] | None:
    target = endpoint(config)
    if not target:
        return None
    path = _path(config, target)
    snapshot = _snapshot(path)
    if snapshot and not refresh and 0 <= time.time() - snapshot[0] < TTL_S:
        return snapshot[1], "cache"
    fetched = time.time()
    try:
        rows = _fetch(target)
    except (OSError, ValueError):
        latest = _snapshot(path) or snapshot
        return (latest[1], "cache") if latest else None
    try:
        with osutil.file_lock(path.with_suffix(".lock"), exclusive=True):
            latest = _snapshot(path)
            if latest and latest[0] > fetched:
                return latest[1], "cache"
            snapshot_json = json.dumps({"fetched": fetched, "models": list(rows.values())})
            osutil.atomic_write_text(path, snapshot_json, private=True)
    except OSError:
        pass  # An unwritable cache must not hide a working service.
    return rows, "live"
