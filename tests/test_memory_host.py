"""Memory stays scoped to the selected conversation and proposals require direct input."""
import json
from unittest.mock import Mock

import pytest

from fakes import FakeResponses, say
from freehand import acp, localcommands, memory, session
from repl_driver import wait_until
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
        assert "Unshared notebook" not in memory.recall(other.cwd, "notebook", session_dir=other.dir, manual=True)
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


@pytest.mark.parametrize("mode", [None, "auto", "off"], ids=["default", "auto", "off"])
def test_first_message_recall_requires_auto_mode(tmp_path, mode):
    srv = FakeResponses([[say("Done.")]])
    client = Client(tmp_path)
    try:
        session.save_setting("api_base", srv.url)
        session.set_trust(tmp_path, True)
        marker = "Notebook format uses grid paper."
        status, origin = client.request("/api/sessions", {})
        assert status == 200
        origin_ctl = client.hub.controller(origin["id"])
        assert "salva" in localcommands.run(origin_ctl, "remember", "--global " + marker)
        if mode is not None:
            route = f"/api/sessions/{origin['id']}/memory-center"
            status, overview = client.request(route, {"action": "overview"})
            assert status == 200
            status, saved = client.request(route, {"action": "settings", "settings": {"mode": mode},
                                                   "settings_revision": overview["settings_revision"]})
            assert status == 200 and saved["settings"]["mode"] == mode

        status, new = client.request("/api/sessions", {})
        assert status == 200 and new["id"] != origin["id"]
        route = f"/api/sessions/{new['id']}"
        status, preview = client.request(route + "/memory-center", {"action": "retrieve", "query": "notebook"})
        assert status == 200
        if mode == "off":
            assert preview["context"] == ""
        else:
            assert marker in preview["context"]
        assert marker in localcommands.run(client.hub.controller(new["id"]), "memory", "notebook")

        seen = []
        client.events(new["id"], seen)
        message = "Help me choose a notebook."
        assert client.request(route + "/message", {"text": message}) == (200, {"result": "started"})
        wait_until(lambda: any(event["type"] == "idle" for event in seen), what="the turn to end")
        text = srv.requests[0]["input"][0]["content"][0]["text"]
        assert text.endswith(message)
        assert (marker in text) == (mode == "auto")
        assert ("<saved_notes>" in text) == (mode == "auto")
    finally:
        client.close()
        srv.close()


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
