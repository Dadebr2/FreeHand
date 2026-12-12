"""The local scheduler is tied to the Desktop server, never to an ACP process."""
import json
import threading
from types import SimpleNamespace

import pytest

from freehand import acp, schedules_model, session, usercommands
from freehand.schedule_service import ScheduleService
from test_server import Client


def test_poll_stops_and_survives_a_temporarily_unreadable_profile(tmp_path, monkeypatch):
    calls, reached, release = [], threading.Event(), threading.Event()

    def tick():
        calls.append(True)
        if len(calls) == 1:
            raise OSError("fixture lock")
        reached.set()
        release.wait(3)

    monkeypatch.setattr(schedules_model, "for_profile", lambda _: SimpleNamespace(tick=tick))
    (tmp_path / "schedules.json").write_text("{}", encoding="utf-8")
    poller = ScheduleService(tmp_path, interval=0.01)
    poller.start()
    try:
        assert reached.wait(10) and poller.active.is_set()
        poller.close()
        assert poller.stopped.is_set()
    finally:
        release.set()
        poller.close()
        poller.thread.join(timeout=10)
    assert not poller.thread.is_alive() and not poller.active.is_set() and len(calls) == 2


def test_desktop_preview_stays_local_and_never_becomes_a_job(tmp_path, isolated_home):
    client = Client(tmp_path)
    try:
        folder = tmp_path / "demo"
        folder.mkdir()
        session.set_trust(folder, True)
        ctl = client.hub.create(folder)
        assert client.hub.schedules.thread.is_alive()
        events, initial = [], ctl.agent.items[:]
        ctl.listeners.append(events.append)
        url = f"/api/sessions/{ctl.dir.name}/message"
        cmd = "/automate preview every 6h -- Local fixture"
        assert usercommands.expand(folder, cmd) == cmd
        assert client.request(url, {"text": cmd}, token=False)[0] in (401, 403)
        assert client.request(url, {"text": cmd, "mode": "queue"})[0] == 409
        assert not (isolated_home / "schedules.json").exists()
        settings = dict(session.read_settings(), model="sample", provider="openai-responses", auth="none",
                        api_base="http://127.0.0.1:1/v1")
        (isolated_home / "config.json").write_text(json.dumps(settings), encoding="utf-8")
        assert client.request(url, {"text": cmd})[0] == 200
        ctl.worker.join(60)
        assert not ctl.worker.is_alive()
        assert any("/automate confirm" in event.get("delta", "") for event in events)
        state = json.loads((isolated_home / "schedules.json").read_text(encoding="utf-8"))
        assert not state["jobs"]
        only, = state["previews"].values()
        assert only["session_id"] == ctl.dir.name
        assert ctl.agent.items == initial and ctl.messages() == []
        commands = isolated_home / "commands"
        commands.mkdir(exist_ok=True)
        (commands / "indirect.md").write_text(cmd, encoding="utf-8")
        assert client.request(url, {"text": "/indirect"})[0] == 400
    finally:
        client.close()
    assert not client.hub.schedules.thread.is_alive()


def test_acp_rejects_unapproved_management_expansions_and_multiple_blocks(monkeypatch):
    ctl = SimpleNamespace(listeners=[], cwd=None)
    peer = acp.Conversation(ctl, None, lambda message: None)
    text = {"type": "text", "text": "/automate status"}
    monkeypatch.setattr(peer, "expand_command", lambda _: text["text"])
    monkeypatch.delenv("FREEHAND_ACP_SCHEDULES", raising=False)
    with pytest.raises(acp.RpcError, match="disabled"):
        peer.prompt(1, [text], None)
    monkeypatch.setenv("FREEHAND_ACP_SCHEDULES", "1")
    for blocks in ([text, text], [{"type": "text", "text": "/indirect"}]):
        with pytest.raises(acp.RpcError, match="directly"):
            peer.prompt(1, blocks, None)
