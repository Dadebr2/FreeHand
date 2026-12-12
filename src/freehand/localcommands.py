"""Local desktop and ACP commands. Never send command management text to a provider."""
from __future__ import annotations

import json
import time

from freehand import insights, memory, session, swarm, usercommands


def parse(text):
    parts = text.strip().split(maxsplit=1)
    if usercommands.independent_review(text):
        return "review", parts[1]
    if parts and parts[0].startswith("/") and parts[0][1:].lower() in usercommands.LOCAL:
        return parts[0][1:].lower(), parts[1] if len(parts) > 1 else ""
    return None


def foreground_swarm(args):
    from freehand import teams
    return bool(args) and not teams.is_control(args)


def run(ctl, name, args):
    if name in ("browser", "research"):
        from freehand import research
        return research.command(ctl, name, args)
    if name == "automate":
        from freehand.runtime import auth
        from freehand.schedules_model import for_profile
        try:
            reply = for_profile(auth.home()).command("/automate " + args, ctl.cwd, session_id=ctl.dir.name)
        except OSError:
            raise ValueError("Could not access local schedule data.") from None
        return "\n".join("    " + row for row in reply.splitlines())
    if name in {"plan", "goal", "handoff", "review"}:
        from freehand import objectives
        return objectives.run(ctl, name, args)
    if name == "team" or (name == "swarm" and args and not foreground_swarm(args)):
        from freehand import teams
        state = ctl.dir / ".state"
        background = name != "swarm" or args != "status"
        if not background:
            sync = state / "swarm.json"
            last = sync.stat().st_mtime_ns if sync.exists() else -1
            background = any(p.stat().st_mtime_ns > last for p in (state / "teams").glob("job-*.json"))
        if background:
            try:
                return teams.command(ctl, name, args)
            except KeyError:
                raise ValueError("Unknown job, team or worker.") from None
            except RuntimeError as exc:
                raise ValueError(str(exc)) from None
    if name in ("budget", "compact", "doctor"):
        from freehand import context_report
        if name == "budget":
            return context_report.budget(ctl.agent)
        if name == "doctor":
            return context_report.doctor(ctl, args)
        return context_report.compact(ctl, args)
    if name in ("checkpoint", "rollback"):
        from freehand import recovery
        if ctl.background_busy() or ctl.shell_proc is not None:
            raise ValueError("Pause active jobs before checking or restoring the workspace.")
        return recovery.run(ctl.snaps, name, args)
    if name == "privacy":
        from freehand import privacy
        return privacy.command(ctl.cwd, args)
    if name == "model-lab":
        from freehand import model_lab_commands
        return model_lab_commands.command(ctl, args)
    if name == "insights":
        data = insights.summarize(ctl.dir, edit=args or None)
        reply = insights.format_summary(data)
        if data["edit_count"]:
            reply += "\n\n" + json.dumps(data["edit"] or data["edits"], ensure_ascii=False, indent=2)
        return reply
    if name == "extensions":
        from freehand import extensions
        return extensions.command(ctl, args)
    if name == "memories":
        if args == "help":
            return ("/memories [overview | list | retrieve | history | save | delete | settings | confirm | dismiss] "
                    "[JSON]\n/memories history {\"query\":\"term\",\"scope\":\"session\"}\n"
                    "Use settings_revision from overview when changing settings.")
        parts = args.split(maxsplit=1)
        try:
            body = json.loads(parts[1]) if len(parts) > 1 else {}
        except (ValueError, RecursionError):
            raise ValueError("Use /memories help for the JSON form.") from None
        if not isinstance(body, dict):
            raise ValueError("Use a JSON object for memory settings.")
        result = memory.handle(ctl, {**body, "action": parts[0] if parts else "overview"})
        return json.dumps(result, ensure_ascii=False, indent=2)
    if name != "swarm":
        return memory.command(ctl.cwd, name, args, session_dir=ctl.dir)
    path = ctl.dir / ".state" / "swarm.json"
    if args == "status":
        if not path.exists():
            return "Nenhuma execução nesta sessão."
        return json.dumps(json.loads(path.read_bytes()), ensure_ascii=False, indent=2)
    words = args.split(maxsplit=1)
    count = 3
    if words and words[0].isdigit():
        count = int(words[0])
        args = words[1] if len(words) == 2 else ""
    if not args:
        return "Use /swarm [2-4] tarefa ou /swarm status."
    manager = swarm.SwarmManager()
    context = "\n".join(str(item.get("text", "")) for item in ctl.history_for_swarm())[-6000:]
    context = context[-max(1, swarm.MAX_INPUT_CHARS - len(args)):]
    trusted = ctl.agent.cfg.get("project_instructions", True) is not False
    worker_context = session.context_block(ctl.cwd, project=trusted, mcp_names=ctl.mcp_names) if ctl.agent.tools else ""
    key = manager.start(args, model=ctl.agent.cfg, cwd=ctl.cwd, parent=ctl.agent,
                        workers=count, context=context, worker_context=worker_context, timeout_s=300)
    ctl.cancel_swarm = lambda: manager.cancel(key)
    last = None
    try:
        while True:
            if ctl.stopping or ctl.closed:
                manager.cancel(key)
            snapshot = manager.status(key)
            state = snapshot["state"]
            if state in swarm.TERMINAL_STATES:
                break
            done = sum(w["state"] == "completed" for w in snapshot["workers"])
            if last != (state, done):
                ctl.emit({"type": "reasoning", "delta": f"Swarm · {state} · {done}/{count}\n"})
                last = state, done
            time.sleep(0.15)
    finally:
        ctl.cancel_swarm = None
    usage = manager.usage(key)
    meta = ctl.agent.meta
    for field, value in usage.items():
        if field == "cost_known":
            meta[field] = meta[field] and value
        elif field in ("cost_usd", "model_latency_s"):
            meta[field] = round(meta.get(field, 0) + value, 6)
        else:
            meta[field] = meta.get(field, 0) + value
    session._atomic_write_json(path, snapshot)
    summary = [f"Swarm · {state}"]
    for worker in snapshot["workers"]:
        error = f" ({worker['error']})" if worker["error"] else ""
        summary.append(f"- {worker['task']} · {worker['state']}{error}")
    return "\n".join(summary) + "\n\n" + (snapshot["result"] or snapshot["error"] or state)
