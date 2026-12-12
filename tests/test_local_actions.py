"""Exercise authenticated Desktop calls and T3's stdio protocol with a local, offline service."""
import re

from fakes import FakeResponses
from freehand import session
from test_acp import Peer, configure
from test_server import Client


def test_desktop_jobs_are_local_and_require_an_explicit_action(tmp_path, monkeypatch):
    client = Client(tmp_path / "project")
    try:
        session.set_trust(client.hub.cwd, True)
        status, result = client.request("/api/sessions", {})
        assert status == 200
        sid = result["id"]
        base = f"/api/sessions/{sid}"
        assert client.request(base + "/jobs", {"args": "status"}, token=False)[0] != 200
        assert client.request(base + "/jobs", {"args": "status"}) == (200, {"text": "No jobs in this session."})
        assert client.request(base + "/message", {"text": "/jobs start echo nope"})[0] == 400
        c = client.hub.controller(sid)
        monkeypatch.setattr(c.jobs, "start", lambda command, **kw: "abcdef012345")
        status, reply = client.request(base + "/jobs", {"args": "start echo ready"})
        assert status == 200 and "abcdef012345" in reply["text"]
        assert not c.agent.items
    finally:
        client.close()


def test_acp_local_actions_require_direct_text_and_explicit_shell_authority(tmp_path, monkeypatch):
    srv = FakeResponses([])
    monkeypatch.delenv("FREEHAND_ACP_JOBS", raising=False)
    configure(srv)
    project = tmp_path / "project"
    project.mkdir()
    peer = Peer()
    try:
        peer.initialize()
        sid = peer.new(project)
        for cmd in ["/doctor", "/checkpoint --list", "/jobs status"]:
            assert peer.response(peer.prompt(sid, cmd))["result"] == {"stopReason": "end_turn"}
        result = peer.response(peer.prompt(sid, "/jobs start echo rejected"))
        assert result["error"]["code"] == -32602
        blocks = [{"type": "text", "text": "/jobs start echo rejected"}, {"type": "text", "text": "attachment"}]
        result = peer.response(peer.send("session/prompt", {"sessionId": sid, "prompt": blocks}))
        assert result["error"]["code"] == -32602
        assert re.search("No jobs", str(peer.seen))
    finally:
        peer.close()
        srv.close()
