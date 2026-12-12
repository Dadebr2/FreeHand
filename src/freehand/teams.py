"""User-controlled team runs. Only the controller can issue a shell grant or choose a provider."""
from __future__ import annotations

from contextlib import contextmanager
import copy
import json
from pathlib import Path
import threading

from freehand import connections, session, swarm, swarm_profiles
from freehand.runtime import auth, osutil

USAGE = ("/swarm --async [1-4] [--team name] [--review] [--tools | --worktree] task\n"
         "/swarm list | status [id] | pause | cancel | resume [--ack] | message | relay | redirect\n"
         "/team list | save <name> <JSON> | delete <name>")
ACTIONS = {"pause", "cancel", "resume", "message", "relay", "redirect", "list", "status"}


def profiles(action="list", name=None, value=None):
    path = auth.home() / "teams.json"
    with osutil.file_lock(path.with_suffix(".lock")):
        saved = json.loads(path.read_bytes()) if path.exists() else {}
        if not isinstance(saved, dict):
            raise ValueError("Invalid teams file. It has been left untouched.")
        if action == "list":
            return saved
        key = swarm_profiles.identifier(name, "team")
        if action == "save":
            if key not in saved and len(saved) >= 64:
                raise ValueError("Remove an unused team before adding another.")
            saved[key] = swarm_profiles.profile(value)
        elif action == "delete":
            if key not in saved:
                raise ValueError("No such team.")
            del saved[key]
        else:
            raise ValueError(USAGE)
        session._atomic_write_json(path, saved)
        return saved


def _trusted(ctl):
    return (ctl.agent.cfg.get("project_instructions", True) is not False
            and session.trust(ctl.cwd) is True)


@contextmanager
def _manager(ctl):
    with ctl.lock:
        if ctl.closed:
            raise ValueError("Session closed.")
        owner = ctl.supervisor
        if owner is None or not owner.begin_control():
            owner = swarm.SwarmSupervisor(ctl.dir / ".state" / "teams")
            owner.begin_control()
            ctl.supervisor = owner
    try:
        yield owner
    finally:
        owner.end_control()


def _bindings(ctl, tools, worktree):
    cfg = copy.deepcopy(ctl.agent.cfg)
    if session.credentials_problem(cfg):
        raise ValueError("Check the selected connection before starting a team.")
    rows = None

    def resolve_model(selector):
        nonlocal rows
        if rows is None:
            rows = {r["id"]: r for r in connections.model_catalog(cfg)["models"]}
        if selector not in rows:
            raise ValueError("A team model is no longer in this connection's catalog.")
        row = rows[selector]
        selected = connections.select_model(cfg, selector, advertised=row)
        if selected.get("api_base") != cfg.get("api_base") or selected.get("api_key_env") != cfg.get("api_key_env"):
            raise ValueError("A worker cannot silently switch the service or credential.")
        return {**selected, "catalog_efforts": row["efforts"]}

    def resolve_skill(name):
        trusted = _trusted(ctl)
        found = next((r for r in session.skills(ctl.cwd, trusted) if r["name"] == name), None)
        if not found:
            raise ValueError("The selected skill is unavailable.")
        path = Path(found["path"]).resolve(strict=True)
        if not any(path.is_relative_to(d.resolve()) for d in session.skill_dirs(ctl.cwd, trusted)):
            raise ValueError("The skill resolves outside the allowed folders.")
        with path.open(encoding="utf-8") as stream:
            return stream.read(swarm_profiles.MAX_SKILL_TEXT + 1)

    result = {"model": {**cfg, "catalog_efforts": session.model_efforts(cfg)},
              "resolve_model": resolve_model, "resolve_skill": resolve_skill}
    if cfg.get("max_cost_usd"):
        raise ValueError("Use synchronous /swarm to share a session cost limit with other turns.")
    if not tools:
        return result
    if not _trusted(ctl) or not ctl.agent.tools:
        raise ValueError("Enable project trust before granting worker commands.")
    # The foreground can start another turn. Its cancellation, tool events and checkpoint must stay independent.
    parent = copy.copy(ctl.agent)
    parent.cfg = cfg
    parent.observer = None
    parent.tools_gate = threading.Event()
    parent._cancel = threading.Event()
    if ctl.locked_elsewhere() or ctl.shell_proc is not None:
        raise ValueError("Finish the foreground command before starting a team.")
    if not worktree:
        from freehand.recovery import Recovery
        from freehand.snapshots import SnapshotError
        try:
            Recovery(ctl.snaps).checkpoint("Before background team")
        except (SnapshotError, OSError) as exc:
            raise ValueError("Could not save the team checkpoint. Check Git and access to the working directory. "
                             "Use /checkpoint to diagnose it, or start a team without tools.") from exc
    parent.tools_gate.set()
    root = ctl.cwd.resolve()
    isolated = (ctl.dir / ".state" / "teams" / "worktrees").resolve()

    def authorize(worker, cwd, command):
        if (ctl.closed or not _trusted(ctl)
                or ctl.agent.cfg.get("shell_environment_policy") != cfg.get("shell_environment_policy")
                or ctl.agent.pre_bash_hook is not parent.pre_bash_hook
                or ctl.agent.post_bash_hook is not parent.post_bash_hook
                or not swarm._supervised_tools(ctl.agent, cfg.get("provider"))):
            return "Parent permission changed."
        path = Path(cwd).resolve(strict=True)
        if worktree:
            if not path.is_relative_to(isolated) or not path.relative_to(isolated).parts:
                return "Unrecognized checkout."
            ident = path.relative_to(isolated).parts[0]
            if not ctl.supervisor.owns_checkout(ident, worker, path):
                return "Unrecognized checkout."
        elif path != root:
            return "Workspace changed."
        return None

    result.update(parent=parent, authorize=authorize)
    return result


def handle(ctl, data):
    action = data.get("action")
    if not isinstance(action, str):
        raise ValueError(USAGE)
    if action == "catalog":
        models = ctl.model_catalog()["models"]
        return {"models": [{"id": r["id"], "efforts": r["efforts"]} for r in models],
                "skills": [r["name"] for r in session.skills(ctl.cwd, _trusted(ctl))]}
    with _manager(ctl) as supervisor:
        return _operate(ctl, supervisor, action, data)


def _operate(ctl, supervisor, action, data):
    ident, worker = data.get("id") or None, data.get("worker") or None
    fields = (ident, worker, data.get("profile") if action == "start" else None)
    if not all(x is None or isinstance(x, str) for x in fields):
        raise ValueError("Invalid selection.")
    if action in ("save", "delete"):
        profiles(action, data.get("name"), data.get("profile"))
    elif action == "start":
        profile = data.get("profile") or None
        saved = profiles()
        if profile and profile not in saved:
            raise ValueError("No such team.")
        tools, worktree = data.get("tools") is True, data.get("worktree") is True
        if worktree and not tools:
            raise ValueError("A worktree requires worker tools.")
        args = _bindings(ctl, tools, worktree)
        context = "\n".join(str(item.get("text", "")) for item in ctl.history_for_swarm())[-6000:]
        room = swarm.MAX_INPUT_CHARS - len(str(data.get("goal") or ""))
        context = context[-room:] if room > 0 else ""
        ident = supervisor.start(data.get("goal"), cwd=ctl.cwd, profile=saved[profile] if profile else None,
                                 workers=data.get("workers", 3), review=data.get("review") is True, timeout_s=300,
                                 isolation="worktree" if worktree else "shared", allow_shell=tools,
                                 context=context, **args)
    elif action in ACTIONS - {"list", "status"}:
        job = supervisor.status(ident)
        if not job:
            raise ValueError("No matching team run.")
        ident = job["id"]
        if action == "message":
            supervisor.message(ident, data.get("text"), worker_id=worker)
        elif action == "relay":
            supervisor.relay(ident, data.get("source"), worker_id=worker)
        elif action == "redirect":
            if not worker:
                raise ValueError("Select a worker to redirect.")
            supervisor.redirect(ident, worker, data.get("text"))
        elif action == "resume":
            args = {}
            if not supervisor.has_grant(ident):
                args = _bindings(ctl, job["allow_shell"], job["isolation"] == "worktree")
            if not supervisor.resume(ident, worker, acknowledge_workspace=data.get("acknowledge") is True, **args):
                raise ValueError("Nothing to resume. Check the job or worker state.")
        elif action == "pause":
            supervisor.pause(ident, worker)
        else:
            supervisor.cancel(ident, worker)
    elif action != "state":
        raise ValueError(USAGE)
    return {"jobs": supervisor.list_jobs(), "job": supervisor.status(ident), "profiles": profiles(),
            "trusted": _trusted(ctl)}


def is_control(args):
    head = (args.split() or [""])[0]
    return head in ACTIONS or head.startswith("--")


def command(ctl, name, args):
    if name == "team":
        parts = args.split(maxsplit=2)
        if not parts or parts == ["list"]:
            result = profiles()
        elif len(parts) == 3 and parts[0] == "save":
            result = profiles("save", parts[1], json.loads(parts[2]))
        elif len(parts) == 2 and parts[0] == "delete":
            result = profiles("delete", parts[1])
        else:
            return USAGE
        return json.dumps(result, ensure_ascii=False, indent=2)
    words = args.split()
    if not words:
        return USAGE
    action = words.pop(0)
    if action in ACTIONS:
        data = {"action": "state" if action in ("list", "status") else action}
        if words and words[0] != "--ack":
            data["id"] = words.pop(0)
        if words and words[0] != "--ack":
            worker = words.pop(0)
            if worker != "*":
                data["worker"] = worker
        if action in ("message", "redirect"):
            data["text"] = " ".join(words)
        elif action == "relay" and len(words) == 1:
            data["source"] = words[0]
        elif action == "resume" and words == ["--ack"]:
            data["acknowledge"] = True
        elif words:
            return USAGE
        result = handle(ctl, data)
        return json.dumps(result["jobs" if action == "list" else "job"], ensure_ascii=False, indent=2)
    words.insert(0, action)
    data = {"action": "start"}
    while words:
        word = words[0]
        if word in ("--review", "--worktree", "--tools", "--async"):
            data[word[2:]] = True
            if word == "--worktree":
                data["tools"] = True
        elif word == "--team" and len(words) > 1:
            words.pop(0)
            data["profile"] = words[0]
        elif word.isdigit() and "workers" not in data:
            data["workers"] = int(word)
        elif word.startswith("--"):
            return USAGE
        else:
            break
        words.pop(0)
    if not words:
        return USAGE
    data["goal"] = " ".join(words)
    result = handle(ctl, data)
    key = result["job"]["id"]
    return f"Swarm · {key}\n/swarm status {key}"
