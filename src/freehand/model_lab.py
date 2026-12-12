"""Model Lab: project preferences and one-shot model requests outside the agent loop."""
from __future__ import annotations

from collections import OrderedDict
from hashlib import sha256
import json
import os
from pathlib import Path
from threading import Lock
from time import monotonic
from typing import Any, Callable

from freehand import connections, providercatalog, session
from freehand.model_lab_transport import run_requests
from freehand.model_lab_usage import usage
from freehand.runtime import auth, osutil
from freehand.workbench import WorkbenchError, require

PROBE_PROMPT = "Reply with exactly the word OK."
_probe_lock = Lock()
_denials: OrderedDict[tuple, float] = OrderedDict()


def _receipt(cwd: Path, ref: dict, route: str, status: str | None = None) -> bool:
    key = (_file(cwd).stem, ref["connection"], ref["model"], route)
    with _probe_lock:
        if status == "model_not_found":
            _denials[key] = monotonic() + 60
            _denials.move_to_end(key)
            if len(_denials) > 128:
                _denials.popitem(last=False)
        elif status is not None:
            _denials.pop(key, None)
        return _denials.get(key, 0) > monotonic()


def _file(cwd: Path) -> Path:
    key = sha256(os.fsencode(os.path.normcase(str(cwd.resolve())))).hexdigest()
    return auth.home() / "model-lab" / f"{key}.json"


def _state(path: Path) -> dict:
    try:
        with path.open("rb") as source:
            raw = source.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError
        data = json.loads(raw)
        if (not isinstance(data, dict) or data.get("version") != 1
                or not isinstance(data.get("favorites"), list) or not isinstance(data.get("profiles"), dict)):
            raise ValueError
        for favorite in data["favorites"]:
            if not isinstance(favorite, dict) or _scope(favorite.get("task")) != favorite.get("task", ""):
                raise ValueError
            _validate_binding({key: value for key, value in favorite.items() if key != "task"})
        for task, profile in data["profiles"].items():
            if _scope(task) != task or not isinstance(profile, dict) or set(profile) != {"primary", "fallback"}:
                raise ValueError
            _validate_binding(profile["primary"])
            if profile["fallback"] is not None:
                _validate_binding(profile["fallback"])
        return data
    except FileNotFoundError:
        return {"version": 1, "favorites": [], "profiles": {}}
    except (OSError, ValueError, RecursionError):
        raise WorkbenchError("Model Lab preferences could not be read.", 409) from None


def _line(value: Any, limit: int, message: str) -> str:
    require(isinstance(value, str) and bool(value.strip()) and len(value) <= limit
            and not any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in value), message)
    return value.strip()


def _ref(value: Any) -> dict:
    require(isinstance(value, dict) and set(value) <= {"connection", "model", "effort"}, "Invalid model selection.")
    ref = {"connection": _line(value.get("connection"), 80, "Choose a saved connection."),
           "model": _line(value.get("model"), 512, "Enter a model ID (1–512 characters).")}
    if value.get("effort") is not None:
        require(value["effort"] in session.modelmetadata.LEVELS, "Invalid reasoning effort.")
        ref["effort"] = value["effort"]
    return ref


def _resolved(cwd: Path, ref: dict) -> tuple[dict, str]:
    cfg = connections.picker_config(ref["connection"], cwd, model=ref["model"], effort=ref.get("effort"))
    return cfg, connections.route_key(cfg)


def _bound(cwd: Path, value: Any) -> dict:
    ref = _ref(value)
    _, route = _resolved(cwd, ref)
    return {"target": ref, "route": route}


def _validate_binding(item: Any) -> None:
    if not isinstance(item, dict) or set(item) != {"target", "route"} or _ref(item["target"]) != item["target"]:
        raise ValueError
    if not isinstance(item["route"], str) or len(item["route"]) != 64:
        raise ValueError


def _key(ref: dict) -> tuple:
    return ref["connection"], ref["model"], ref.get("effort")


def _scope(value: Any) -> str:
    return "" if value in (None, "") else _line(value, 80, "Enter a task key (1–80 characters).")


def overview(cwd: Path) -> dict:
    stored = _state(_file(cwd))
    settings = connections.materialize(session.read_settings())
    return {
        "active": settings["active_connection"],
        "connections": [{"id": key, "name": item["name"]} for key, item in settings["connections"].items()],
        "favorites": [{**item["target"], **({"task": item["task"]} if item.get("task") else {})}
                      for item in stored["favorites"]],
        "profiles": [{"task": task, "primary": item["primary"]["target"],
                      "fallback": item["fallback"]["target"] if item["fallback"] else None}
                     for task, item in sorted(stored["profiles"].items())],
    }


def mutate(cwd: Path, action: str, request: dict) -> dict:
    path = _file(cwd)
    if action == "favorite":
        ref = _ref(request.get("target"))
        task = _scope(request.get("task"))
        enabled = request.get("enabled")
        require(type(enabled) is bool, "Choose whether to save or remove the favorite.")
        bound = {**_bound(cwd, ref), "task": task} if enabled else None
    elif action == "profile":
        task = _scope(request.get("task"))
        primary = _bound(cwd, request.get("primary"))
        fallback = None
        if request.get("fallback") is not None:
            require(request.get("allow_failover") is True, "Explicitly enable preflight failover for this profile.")
            fallback = _bound(cwd, request["fallback"])
            require(primary["target"]["connection"] == fallback["target"]["connection"]
                    and primary["route"] == fallback["route"]
                    and primary["target"]["model"] != fallback["target"]["model"],
                    "Fallback must be another model on the same connection, endpoint and account.")
    elif action == "delete-profile":
        task = _scope(request.get("task"))
    else:
        raise WorkbenchError("Unknown Model Lab action.", 404)
    try:
        with osutil.file_lock(path.with_suffix(".lock")):
            data = _state(path)
            if action == "favorite":
                rows = [item for item in data["favorites"]
                        if (item.get("task", ""), _key(item["target"])) != (task, _key(ref))]
                if bound is not None:
                    require(len(rows) < 40, "Save up to 40 favorites per project.")
                    rows.append(bound)
                data["favorites"] = rows
            elif action == "profile":
                require(task in data["profiles"] or len(data["profiles"]) < 50, "Save up to 50 profiles per project.")
                data["profiles"][task] = {"primary": primary, "fallback": fallback}
            else:
                data["profiles"].pop(task, None)
            osutil.atomic_write_text(path, json.dumps(data, ensure_ascii=False) + "\n", private=True)
    except OSError:
        raise WorkbenchError("Could not save Model Lab preferences.", 500) from None
    return overview(cwd)


def initial_selection(cwd: Path, task: str | None = None, *, new_session: bool,
                      primary_available: Callable[[dict], bool | None] | None = None) -> dict | None:
    """Choose a target once, before creating a session or handling any prompt.

    The optional callback sees only a public model selection. Only definite False permits fallback.
    """
    if new_session is not True:
        return None
    profiles = _state(_file(cwd))["profiles"]
    requested = _scope(task)
    scope = requested if requested in profiles else ""
    profile = profiles.get(scope)
    if profile is None:
        return None
    selected = profile["primary"]
    ref = selected["target"]
    config, route = _resolved(cwd, ref)
    require(route == selected["route"], "The profile's connection changed. Review and save the profile again.", 409)
    switched = False
    denied = (primary_available(dict(ref)) is False if primary_available is not None
              else profile["fallback"] is not None and _receipt(cwd, ref, route))
    if denied:
        fallback = profile["fallback"]
        require(fallback is not None, "The primary failed preflight. This profile has no fallback enabled.", 409)
        ref = fallback["target"]
        candidate, other = _resolved(cwd, ref)
        require(other == fallback["route"] == route and candidate["connection_id"] == config["connection_id"],
                "The fallback's route changed. Review and save the profile again.", 409)
        require(not _receipt(cwd, ref, other), "The fallback is also known to be unavailable.", 409)
        config, switched = candidate, True
    return {"target": dict(ref), "config": config, "task": scope, "used_fallback": switched}


def project(ctl) -> Path:
    """The selected project owns worktree profiles. Unattached sessions get their own scope."""
    return Path(session.project_path(session.info(ctl.dir)) or ctl.cwd)


def selection(cwd, task=None, *, explicit=False):
    if explicit or cwd is None:
        require(task is None, "Choose a project and clear any explicit model before selecting a profile.")
        return None
    choice = initial_selection(cwd, task, new_session=True)
    if task is not None:
        require(choice is not None and choice["task"] == _scope(task), "Save this profile before using it.", 409)
    return choice


def public_choice(choice):
    return {k: choice[k] for k in ("target", "task", "used_fallback")}


def session_overrides(choice: dict) -> dict:
    """Pass to session.create(overrides=...), preserving the host's chosen workdir and other session flags."""
    config = choice["config"]
    keys = (*session.CONNECTION_SETTINGS, "accounts", "connection_id", "model_defaults", "catalog_efforts")
    return {key: config.get(key) for key in keys}


def catalog(cwd: Path, request: dict) -> dict:
    connection = _line(request.get("connection"), 80, "Choose a saved connection.")
    cfg = connections.picker_config(connection, cwd)
    # A group used from an interactive command should not block on provider SDKs or sign-in.
    return connections.model_catalog(cfg, refresh=request.get("refresh") is True,
                                     offline=not bool(providercatalog.endpoint(cfg)))


def dispatch(cwd: Path, action: str, request: dict | None = None, *, journal: Path | None = None) -> dict:
    """Shared Web/slash API. The host supplies the authorized project and optional current journal."""
    request = {} if request is None else request
    require(isinstance(request, dict), "Expected a Model Lab request object.")
    if action == "overview":
        return overview(cwd)
    if action == "catalog":
        return catalog(cwd, request)
    if action in ("favorite", "profile", "delete-profile"):
        return mutate(cwd, action, request)
    if action == "usage":
        return usage(cwd, journal=journal)
    require(action in ("probe", "compare"), "Unknown Model Lab action.", 404)
    require(request.get("confirm") is True, "Confirm that this sends a model request and may incur charges.")
    if action == "probe":
        refs, prompt = [_ref(request.get("target"))], PROBE_PROMPT
    else:
        targets = request.get("targets")
        require(isinstance(targets, list) and 2 <= len(targets) <= 4, "Choose two to four models to compare.")
        refs = [_ref(item) for item in targets]
        require(len({_key(ref) for ref in refs}) == len(refs), "Choose distinct model and effort combinations.")
        prompt = request.get("prompt")
        require(isinstance(prompt, str) and bool(prompt.strip()) and not any(
            0xD800 <= ord(c) <= 0xDFFF for c in prompt) and len(prompt.encode("utf-8")) <= 8192,
                "Enter comparison text (up to 8192 bytes).")
    configs = [_resolved(cwd, ref) for ref in refs]
    effective = {(route, cfg["model"], cfg.get("reasoning_effort") if cfg.get("catalog_efforts") != [] else None)
                 for cfg, route in configs}
    require(len(effective) == len(refs), "Some selections resolve to the same model and effort.")
    items = run_requests([(ref, cfg) for ref, (cfg, _) in zip(refs, configs)], prompt, show_text=action == "compare")
    if action == "probe":
        _receipt(cwd, refs[0], configs[0][1], items[0]["status"])
    return {"items": items}
