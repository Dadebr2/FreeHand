"""Verify direct objectives and reviews use the local controller on both transports."""
import json
import threading

import pytest

from freehand import acp, localcommands, objectives_runtime, session, usercommands
from test_server import Client


def test_default_review_is_preserved_and_independent_review_is_never_expanded(tmp_path):
    assert "Do not change any file" in usercommands.expand(tmp_path, "/review")
    assert localcommands.parse("/review") is None
    assert localcommands.parse("/review --independent-typo") is None
    cmd = "/review --independent --model checker -- Scope and evidence"
    assert usercommands.expand(tmp_path, cmd) == cmd
    assert localcommands.parse(cmd) == ("review", cmd.split(" ", 1)[1])
    assert acp.content([{"type": "text", "text": cmd}], lambda value: usercommands.expand(tmp_path, value))[0] == cmd


def test_desktop_renames_a_completed_plan_step_through_message_api(tmp_path):
    session.set_trust(tmp_path, True)
    client = Client(tmp_path)
    try:
        ctl = client.hub.create(tmp_path)
        events = []
        ctl.listeners.append(events.append)
        for command in ("/plan add Inspect result", "/plan done 1", "/plan rename 1 Inspect fixture output"):
            status, reply = client.request(f"/api/sessions/{ctl.dir.name}/message", {"text": command})
            assert status == 200 and reply["result"] == "started"
            ctl.worker.join(60)
            assert not ctl.worker.is_alive()
        assert any("1. [x] Inspect fixture output" in event.get("delta", "") for event in events)
        assert ctl.messages() == []
    finally:
        client.close()


def test_exclusive_goal_is_separate_from_history_and_reports_changes_once(monkeypatch, tmp_path):
    session.set_trust(tmp_path, True)
    client = Client(tmp_path)
    try:
        ctl = client.hub.create(tmp_path)
        initial = ctl.agent.items[:]
        events = []
        marshalled = []
        ctl.listeners.append(events.append)

        def execute(host, goal, count, save):
            assert host is ctl and host.agent.tools_gate.is_set()
            assert count == 1
            goal.update(report="Proposed evidence", execution="awaiting operator verification")
            save()

        def checkpoint(label, record):
            ready = threading.Event()
            record("fixture-commit")
            ready.set()
            return ready

        monkeypatch.setattr(ctl.snaps, "checkpoint_async", checkpoint)
        monkeypatch.setattr(objectives_runtime, "execute_goal", execute)
        monkeypatch.setattr(ctl, "report_changes", marshalled.append)
        data = json.dumps({"objective": "Verify the sample", "criteria": ["Has evidence"]})
        assert "No goal" in ctl.exclusive_command("goal", "run 1")
        for command in ("/plan add Inspect result", "/goal set " + data, "/goal run 8", "/goal run 1"):
            status, reply = client.request(f"/api/sessions/{ctl.dir.name}/message", {"text": command})
            assert status == 200 and reply["result"] == "started"
            ctl.worker.join(60)
            assert not ctl.worker.is_alive()
        assert ctl.agent.items == initial
        assert any("Proposed evidence" in event.get("delta", "") for event in events)
        assert ctl.agent.tools_gate is None and marshalled == ["fixture-commit"]
        assert ctl.messages() == []
        assert "Inspect result" in ctl.exclusive_command("plan", "status")
        assert "Has evidence" in ctl.exclusive_command("goal", "verify 1 Fixture inspected")
        assert "Has evidence" in ctl.exclusive_command("goal", "run")
        assert marshalled == ["fixture-commit"]
        with pytest.raises(ValueError):
            ctl.exclusive_command("goal", "verify 9 Wrong ID")
    finally:
        client.close()
