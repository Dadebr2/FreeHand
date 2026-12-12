"""Explicit local objectives. The calling host holds the session lock."""
from __future__ import annotations

import json
from pathlib import Path
import re
from uuid import uuid4

from freehand import session
from freehand.runtime import osutil

MAX_TEXT = 2400
MAX_STEPS = 20
MAX_STATE = 256_000
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}\Z")
TRANSFER = re.compile(r"[a-f0-9]{32}\Z")
PLAN_HELP = ('/plan set ["First step", "Second step"] · /plan add STEP · /plan rename N NEW_TEXT · '
             '/plan done N · /plan reopen N · /plan status')
GOAL_HELP = ('/goal set {"objective":"...","criteria":["..."]} · /goal run [1-4] · '
             '/goal verify N EVIDENCE · /goal reopen N · /goal status')
HANDOFF_HELP = ('/handoff send TARGET {"summary":"...","status":"...","tasks":["..."]} · '
                '/handoff receive SOURCE RECEIPT · /handoff show RECEIPT')


def _words(value):
    parts = value.split(maxsplit=1)
    return (parts + [""])[:2] if parts else ("", "")


def _text(value, limit, label):
    if (not isinstance(value, str) or not value.strip() or len(value) > limit
            or any((ord(c) < 32 and c not in "\n\t") or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError(f"{label} must be nonempty text of at most {limit} characters with no control codes.")
    return value.strip()


def _lines(value, label, *, empty=False):
    if not isinstance(value, list) or not (int(not empty) <= len(value) <= MAX_STEPS):
        raise ValueError(f"Provide {0 if empty else 1}–{MAX_STEPS} {label.lower()} entries in a JSON array.")
    lines = [_text(line, 500, label) for line in value]
    if len(set(lines)) != len(lines) or any("\n" in line for line in lines):
        raise ValueError(f"{label} entries must be distinct and fit on one line.")
    return lines


def _json(text):
    try:
        return json.loads(text)
    except (ValueError, RecursionError):
        raise ValueError("Invalid JSON. See the command help for an example.") from None


def _object(raw, keys):
    value = _json(raw)
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError(f"Supply a JSON object with these fields: {', '.join(keys)}.")
    return value


def _scope(base, *parts):
    path = base.joinpath(*parts)
    if path.resolve() != base.resolve().joinpath(*parts):
        raise ValueError("Objectives cannot use redirected storage.")
    return path


def _read(path, default=None):
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_STATE + 1)
    except FileNotFoundError:
        return default
    try:
        value = json.loads(raw) if len(raw) <= MAX_STATE else None
    except (ValueError, RecursionError):
        value = None
    if not isinstance(value, dict):
        raise ValueError("Cannot read the local objectives record. The existing file was kept.")
    return value


def _load(path):
    data = _read(path)
    if data is None:
        return None
    if data.get("version") != 1:
        raise ValueError("Unsupported objectives record version. The existing file was kept.")
    return data


def _save(path, record):
    raw = json.dumps({"version": 1, **record}, ensure_ascii=False, indent=2) + "\n"
    if len(raw.encode("utf-8")) > MAX_STATE:
        raise ValueError("The local objectives record is too large.")
    osutil.atomic_write_text(path, raw, private=True, fsync=True)


def _index(value, n):
    if not re.fullmatch(r"[1-9][0-9]?", value) or int(value) > n:
        raise ValueError(f"Choose an entry number from 1 to {n}.")
    return int(value) - 1


def _plan(path, args):
    action, raw = _words(args)
    if action not in ("", "status", "set", "add", "rename", "done", "reopen"):
        return PLAN_HELP
    stored = _load(path) or {"steps": []}
    steps = stored["steps"]
    if action == "set":
        steps = [{"text": line, "done": False} for line in _lines(_json(raw), "Step")]
    elif action == "add":
        line = _lines([raw], "Step")[0]
        if len(steps) >= MAX_STEPS or any(step["text"] == line for step in steps):
            raise ValueError("The plan already contains that step or has reached the step limit.")
        steps.append({"text": line, "done": False})
    elif action == "rename":
        number, title = _words(raw)
        index = _index(number, len(steps))
        line = _lines([title], "Step")[0]
        if any(i != index and step["text"] == line for i, step in enumerate(steps)):
            raise ValueError("The plan already contains that step.")
        steps[index]["text"] = line
        _save(path, stored)
    elif action in ("done", "reopen"):
        steps[_index(raw, len(steps))]["done"] = action == "done"
    elif raw:
        return PLAN_HELP
    if action in ("set", "add", "done", "reopen"):
        _save(path, {"steps": steps})
    if not steps:
        return "No plan in this session. " + PLAN_HELP
    return "Plan\n" + "\n".join(f"{i}. [{'x' if s['done'] else ' '}] {s['text']}" for i, s in enumerate(steps, 1))


def _goal_status(goal):
    criteria = goal["criteria"]
    passed = sum(c["evidence"] is not None for c in criteria)
    report = [f"Goal: {goal['objective']}", f"Acceptance: {passed}/{len(criteria)} criteria verified by the operator."]
    for i, criterion in enumerate(criteria, 1):
        evidence = criterion["evidence"]
        report.append(f"{i}. [{'x' if evidence is not None else ' '}] {criterion['text']}")
        if evidence is not None:
            report.append("   Evidence: " + evidence.replace("\n", "\n   "))
    status = goal["execution"]
    if status == "running":
        status = "interrupted (previous execution did not record an outcome; inspect the workspace before resuming)"
    if passed == len(criteria):
        report.insert(1, "Complete by operator verification.")
    report.append(f"Execution: {status} · {goal['iterations']} started iteration(s) for this goal.")
    if goal["report"]:
        report.append("Latest model report (unverified):\n" + goal["report"])
    return "\n".join(report)


def _goal(ctl, path, args):
    action, raw = _words(args)
    if action == "help" or action not in ("", "status", "set", "run", "verify", "reopen"):
        return GOAL_HELP
    goal = _load(path)
    if action == "set":
        new = _object(raw, ("objective", "criteria"))
        goal = {"objective": _text(new["objective"], MAX_TEXT, "Objective"), "execution": "not started",
                "criteria": [{"text": c, "evidence": None} for c in _lines(new["criteria"], "Criterion")],
                "iterations": 0, "report": ""}
        _save(path, goal)
    elif not goal:
        return "No goal in this session. " + GOAL_HELP
    elif action in ("verify", "reopen"):
        index, evidence = _words(raw)
        criterion = goal["criteria"][_index(index, len(goal["criteria"]))]
        if action == "reopen" and evidence:
            return GOAL_HELP
        criterion["evidence"] = _text(evidence, 1000, "Observable evidence") if action == "verify" else None
        _save(path, goal)
    elif action == "run":
        if raw and raw not in ("1", "2", "3", "4"):
            return GOAL_HELP
        if all(c["evidence"] is not None for c in goal["criteria"]):
            return _goal_status(goal)
        from freehand import objectives_runtime
        with ctl.goal_workspace():
            objectives_runtime.execute_goal(ctl, goal, int(raw or "2"), lambda: _save(path, goal))
    elif raw:
        return GOAL_HELP
    return _goal_status(goal)


def _named_session(root, name):
    if not ID.fullmatch(name):
        raise ValueError("Use an exact local session ID.")
    directory = _scope(root, name)
    if not directory.is_dir():
        raise ValueError("Local session not found. Use its exact session ID.")
    info = _read(_scope(directory, "session.json"))
    if not info or info.get("id") != name:
        raise ValueError("Local session not found. Use its exact session ID.")
    project = session.project_path(info)
    if not isinstance(project, str) or not Path(project).is_absolute():
        raise ValueError("Handoff requires both sessions to belong to the same project.")
    return directory, osutil.norm_path_key(project)


def _same_project(root, name, project, current):
    directory, selected = _named_session(root, name)
    if selected != project or directory.resolve() == current.resolve():
        raise ValueError("Choose a different session in the same project.")
    return directory


def _receipt(record):
    tasks = "\n".join(f"{i}. {task}" for i, task in enumerate(record["tasks"], 1)) or "(none)"
    return (f"Handoff {record['receipt']} from {record['source']}\nSummary: {record['summary']}\n"
            f"Status: {record['status']}\nTasks:\n{tasks}")


def _handoff(current, args):
    action, raw = _words(args)
    if action not in ("send", "receive", "show"):
        return HANDOFF_HELP
    root = session.sessions_dir()
    directory, project = _named_session(root, current.name)
    if directory.resolve() != current.resolve():
        raise ValueError("Handoff requires a session from the current local profile.")
    if action == "send":
        target, raw = _words(raw)
        _same_project(root, target, project, current)
        fields = _object(raw, ("summary", "status", "tasks"))
        receipt = uuid4().hex
        record = {"source": current.name, "target": target, "project": project, "receipt": receipt,
                  "summary": _text(fields["summary"], MAX_TEXT, "Summary"),
                  "status": _text(fields["status"], 500, "Status"),
                  "tasks": _lines(fields["tasks"], "Task", empty=True)}
        _save(_scope(current, ".state", "objectives", "sent", receipt + ".json"), record)
        return f"Handoff staged locally. In {target}, run /handoff receive {current.name} {receipt}"
    if action == "receive":
        source, raw = _words(raw)
        other = _same_project(root, source, project, current)
    if not TRANSFER.fullmatch(raw):
        raise ValueError("Use the complete handoff receipt ID.")
    inbox = _scope(current, ".state", "objectives", "received", raw + ".json")
    path = _scope(other, ".state", "objectives", "sent", raw + ".json") if action == "receive" else inbox
    record = _load(path)
    if (not record or record.get("target") != current.name or record.get("project") != project
            or record.get("receipt") != raw or (action == "receive" and record.get("source") != source)):
        raise ValueError("No matching handoff addressed to this session.")
    if action == "receive":
        _save(inbox, record)
    return _receipt(record)


def run(ctl, name, args):
    """Dispatch a command typed by the user on the host's exclusive local worker; return display text."""
    if not isinstance(args, str) or len(args) > 45_000:
        raise ValueError("Objectives command is too large.")
    args = args.replace("\r\n", "\n")
    if name == "review":
        from freehand import objectives_runtime
        return objectives_runtime.review(ctl, args)
    if name == "handoff":
        return _handoff(ctl.dir, args)
    if name == "plan":
        return _plan(_scope(ctl.dir, ".state", "objectives", "plan.json"), args)
    if name == "goal":
        return _goal(ctl, _scope(ctl.dir, ".state", "objectives", "goal.json"), args)
    raise ValueError("Unknown objectives command.")
