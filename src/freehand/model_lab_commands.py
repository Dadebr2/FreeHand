"""Local slash command for hosts that do not render the Model Lab panel."""
from __future__ import annotations

import json
from pathlib import Path

from freehand import model_lab
from freehand.model_lab import dispatch
from freehand.workbench import WorkbenchError, require

HELP = """Model Lab · project-local command
/model-lab overview  — list connection IDs, favorites and profiles
/model-lab catalog {"connection":"current","refresh":true,"offset":0}
/model-lab probe {"target":{"connection":"current","model":"MODEL"},"confirm":true}
/model-lab compare {"targets":[{"connection":"current","model":"A"},{"connection":"current","model":"B"}],\
"prompt":"Text to compare","confirm":true}
/model-lab favorite {"target":{"connection":"current","model":"MODEL","effort":"medium"},"enabled":true}
/model-lab profile {"task":"review","primary":{"connection":"current","model":"MODEL"}}
/model-lab delete-profile {"task":"review"}
/model-lab use [task]  — apply a saved profile before the first prompt\n/model-lab usage  — recorded calls by model and latest context for this conversation

Target fields: connection ID, model ID and optional effort. Omit task for the project default.
To save a preflight fallback, add a fallback target on the same route and "allow_failover":true.
Probe sends a fixed text. Compare sends only the prompt you type; both may incur charges."""


def command(ctl, args):
    project = model_lab.project(ctl)
    parts = args.split(maxsplit=1)
    try:
        if not parts or parts[0] != "use":
            return run(project, args, journal=ctl.dir / "log" / "journal.jsonl")
        with ctl.lock, ctl.agent._session_lock():
            ctl.agent.sync()
            require(ctl.fresh and not ctl.agent.items and not ctl.background_busy(),
                    "Choose a model profile before the first turn in a new session.")
            choice = model_lab.selection(project, parts[1] if len(parts) > 1 else "")
            changes = model_lab.session_overrides(choice)
            ctl._apply_model_config(changes, set())
        return json.dumps(model_lab.public_choice(choice), indent=2, ensure_ascii=False)
    except WorkbenchError as exc:
        raise ValueError(str(exc)) from None


def run(cwd: Path, args: str, *, journal: Path | None = None) -> str:
    """Run locally and return display text. The host intercepts the command before any Agent turn or journaling."""
    parts = args.strip().split(maxsplit=1)
    name, raw = (parts + [""])[:2] if parts else ("help", "")
    if name == "help":
        return HELP
    require(len(raw) <= 65_536, "Model Lab command is too large.")
    try:
        payload = json.loads(raw) if raw else {}
    except (ValueError, RecursionError):
        raise WorkbenchError("Use a JSON object after the action. See /model-lab help.") from None
    offset = 0
    if name == "catalog" and isinstance(payload, dict):
        offset = payload.pop("offset", 0)
        require(type(offset) is int and offset >= 0, "Catalog offset must be a nonnegative integer.")
    data = dispatch(cwd, name, payload, journal=journal)
    if name == "catalog":
        rows = data["models"]
        data["models"] = rows[offset:offset + 30]
        data["next_offset"] = offset + 30 if offset + 30 < len(rows) else None
    return json.dumps(data, indent=2, ensure_ascii=False)
