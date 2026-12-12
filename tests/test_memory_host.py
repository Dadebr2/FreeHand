"""Memory stays scoped to the selected conversation and proposals require direct input."""
import json
from unittest.mock import Mock

from freehand import acp, localcommands, memory, session
from test_server import Client


def test_unattached_conversation_stays_private_on_both_transports(tmp_path):
    client = Client(tmp_path)
    try:
        def create():
            status, body = client.request("/api/sessions", {"project": None})
            assert status == 200
            return client.hub.controller(body["id"])
        first = create()
        other = create()
        assert "salva" in localcommands.run(first, "remember", "Unshared notebook marker")
        route = "/api/sessions/" + first.dir.name + "/memory-center"
        assert client.request(route, {"action": "overview"}, token=False)[0] in (401, 403)
        status, result = client.request(route, {"action": "overview"})
        assert status == 200 and result["notes"][0]["scope"] == "session"
        assert "Unshared notebook" not in localcommands.run(other, "memory", "")
        assert "Unshared notebook" not in memory.recall(other.cwd, "notebook", session_dir=other.dir)
        assert json.loads(localcommands.run(other, "memories", ""))["notes"] == []
        update = {"settings_revision": result["settings_revision"], "settings": {"learning": True}}
        assert client.request(route, {"action": "settings", **update})[0] == 200
        assert client.request(route, {"action": "settings", **update})[0] == 400
        assert memory.propose(first.cwd, first.dir, "Lembre que eu prefiro gráficos")
        state = json.loads(localcommands.run(first, "memories", "overview"))
        assert len(state["proposals"]) == 1 and len(state["notes"]) == 1
        assert not json.loads(localcommands.run(other, "memories", "overview"))["proposals"]
        reply = localcommands.run(first, "memories", "confirm " + json.dumps({
            "proposal": state["proposals"][0]["id"], "scope": "session"}))
        assert "gráficos" in reply
        assert "gráficos" not in localcommands.run(other, "memory", "")
    finally:
        client.close()


def test_learning_admission_excludes_expanded_or_queued_input(tmp_path, monkeypatch):
    session.set_trust(tmp_path, True)
    client = Client(tmp_path)
    try:
        sid = client.request("/api/sessions", {})[1]["id"]
        controller = client.hub.controller(sid)
        admitted = Mock(side_effect=["started", "started", "queued", "started"])
        monkeypatch.setattr(controller, "send", admitted)
        proposed = Mock()
        monkeypatch.setattr(memory, "propose", proposed)
        text = "Remember that I prefer tables"
        for msg in ("/review", "/memory search", "Remember that this is queued", text):
            assert client.request("/api/sessions/" + sid + "/message", {"text": msg})[0] == 200
        proposed.assert_called_once_with(controller.cwd, controller.dir, text)
    finally:
        client.close()


def test_acp_skips_proposal_for_embedded_content(monkeypatch):
    ctl = Mock(closed=False, listeners=[])
    ctl.send.return_value = "started"
    ctl.agent.cfg = {}
    monkeypatch.setattr(acp.session, "credentials_problem", lambda _: None)
    conv = acp.Conversation(ctl, Mock(), lambda _: None)
    proposed = Mock()
    monkeypatch.setattr(memory, "propose", proposed)
    text = "Remember that I prefer a table"
    conv.prompt(1, [{"type": "resource", "resource": {"uri": "file:///sample", "text": text}}], Mock())
    conv.finished.join(10)
    proposed.assert_not_called()
    conv.prompt(2, [{"type": "text", "text": text}], Mock())
    conv.finished.join(10)
    proposed.assert_called_once_with(ctl.cwd, ctl.dir, text)
