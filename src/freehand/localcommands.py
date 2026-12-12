"""Local desktop and ACP commands. Never send command management text to a provider."""
from __future__ import annotations

import json
import time

from freehand import insights, memory, swarm, usercommands


def parse(text):
    parts = text.strip().split(maxsplit=1)
    if parts and parts[0].startswith("/") and parts[0][1:].lower() in usercommands.LOCAL:
        return parts[0][1:].lower(), parts[1] if len(parts) > 1 else ""
    return None


def run(ctl, name, args):
    if name == "insights":
        data = insights.summarize(ctl.dir, edit=args or None)
        reply = insights.format_summary(data)
        if data["edit_count"]:
            reply += "\n\n" + json.dumps(data["edit"] or data["edits"], ensure_ascii=False, indent=2)
        return reply
    if name != "swarm":
        return memory.command(ctl.cwd, name, args)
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
    key = manager.start(args, model=ctl.agent.cfg, cwd=ctl.cwd, workers=count, context=context, timeout_s=300)
    last = None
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
    from freehand import session
    session._atomic_write_json(path, snapshot)
    summary = [f"Swarm · {state}", *(f"- {w['task']} · {w['state']}" for w in snapshot["workers"])]
    return "\n".join(summary) + "\n\n" + (snapshot["result"] or snapshot["error"] or state)
