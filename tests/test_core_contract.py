"""Offline reference tasks. Only the first request is compared across implementations."""
import importlib.util
import json
import os
from pathlib import Path
import runpy

import pytest

from fakes import FakeResponses, call, expected_prompt, py_cmd, say
from freehand import session
from freehand.control import Controller
from freehand.runtime import compaction, progress

GUARD = runpy.run_path(str(Path(__file__).resolve().parents[1] / ".github/scripts/core_guard.py"))


def test_reject_new_differences_on_either_side():
    def definitions(body):
        return GUARD["definitions"](f"class Agent:\n    def submit(self): return {body}\n")

    upstream, port, changed = map(definitions, ("1", "2", "3"))
    drift = GUARD["drift"]
    assert not list(drift(upstream, port, upstream, port))
    assert not list(drift(changed, changed, upstream, port))
    for left, right in ((upstream, changed), (changed, port), (upstream, {}), ({}, port)):
        assert list(drift(left, right, upstream, port))


@pytest.mark.parametrize("web", [False, True], ids=["acp", "desktop"])
def test_standard_turn(tmp_path, isolated_home, monkeypatch, web):
    work = tmp_path / "project"
    work.mkdir()
    # Keep machine-specific paths out of the comparison and make any extra context visible.
    monkeypatch.setattr(session, "environment", lambda cwd: "reference")
    skill = isolated_home / "skills" / "manual" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: manual\ndisable-model-invocation: true\n---\nPRIVATE_SKILL", encoding="utf-8")
    if importlib.util.find_spec("freehand.memory"):
        from freehand import memory
        memory.command(work, "remember", "--global PRIVATE_NOTE")

    if os.environ.get("FREEHAND_REFERENCE_SRC"):
        root = Path(os.environ["FREEHAND_REFERENCE_SRC"])
        assert Path(session.__file__).resolve().is_relative_to(root.resolve())
    command = "echo 42 > answer.txt; cat answer.txt"
    if os.name == "nt":
        command = py_cmd("from pathlib import Path; Path('answer.txt').write_text('42'); print(42)")
    server = FakeResponses([[call("bash", 1, command=command, timeout_s=30)], [say("42")], [say("done")]])
    try:
        folder = session.create(work, interactive=True, web=web, overrides={"api_base": server.url, "auth": "none"})
        ctl = Controller(folder, work)
        assert not compaction.settings(ctl.agent.cfg)["enabled"]
        assert ctl.turn("Compute 6 * 7", [])
        assert (work / "answer.txt").read_text().strip() == "42"
        assert ctl.turn("Finish", [])
    finally:
        server.close()

    first, second, followup = server.requests
    expected = expected_prompt(folder) + (session.DISPLAY_NOTE if web else "") + session.INTERACTIVE_NOTE
    assert first["instructions"] == expected + progress.PROMPT
    assert len(first["tools"]) == 1
    tool = first["tools"][0]
    assert tool["name"] == "bash" and tool["parameters"]["properties"]["timeout_s"]["type"] == "integer"
    text = "<context>\n<environment>\nreference\n</environment>\n</context>\n\nCompute 6 * 7"
    assert first["input"] == [{"type": "message", "role": "user", "content": [{"type": "input_text", "text": text}]}]
    assert any(x.get("type") == "function_call_output" and "42" in x["output"] for x in second["input"])
    assert followup["input"][-1]["content"][0]["text"] == "Finish"
    assert "PRIVATE_" not in json.dumps(server.requests)
    if out := os.environ.get("FREEHAND_REFERENCE_DIR"):
        payload = {k: first[k] for k in ("instructions", "tools", "input")}
        payload["instructions"] = payload["instructions"].replace(str(folder / "transcript.json"), "<transcript>")
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        mode = "desktop" if web else "acp"
        (Path(out) / f"{mode}.json").write_text(raw, encoding="utf-8")
        print(f"{mode} initial context, normalized JSON: {len(raw.encode())} bytes")
