"""Model Lab integration in Desktop and ACP. All providers are offline."""
import json

import pytest

from freehand import acp, localcommands, model_lab, session
from freehand.workbench import WorkbenchError
from test_model_lab import settings, target
from test_server import Client


def prepare(project):
    settings("http://127.0.0.1:1/v1")
    session.set_trust(project, True)
    for task, name in [("", "demo/b"), ("research", "demo/c")]:
        model_lab.dispatch(project, "profile", {"primary": target(name), "task": task})


def test_desktop_profiles_and_explicit_override(tmp_path):
    prepare(tmp_path)
    client = Client(tmp_path)
    try:
        status, made = client.request("/api/sessions", {})
        assert status == 200, made
        assert made["model_profile"] == {"target": target("demo/b"), "task": "", "used_fallback": False}
        sid = made["id"]
        ctl = client.hub.controller(sid)
        assert ctl.agent.cfg["model"] == "demo/b"
        path = "/api/sessions/" + sid + "/model-lab"
        assert client.request(path, {"operation": "overview"}, token=False)[0] in (401, 403)
        status, overview = client.request(path, {"operation": "overview"})
        assert status == 200 and len(overview["profiles"]) == 2
        assert client.request(path, {"operation": "probe", "payload": {"target": target("demo/b")}})[0] == 400
        status, explicit = client.request("/api/sessions", {"explicit_model": True})
        assert status == 200 and "model_profile" not in explicit
        assert client.hub.controller(explicit["id"]).agent.cfg["model"] == "demo/a"
        assert client.request("/api/sessions", {"profile_task": "removed"})[0] == 409
        status, named = client.request("/api/sessions", {"profile_task": "research"})
        assert status == 200 and client.hub.controller(named["id"]).agent.cfg["model"] == "demo/c"
        assert ctl.agent.cfg["model"] == "demo/b" and session.load_settings()["model"] == "demo/a"
    finally:
        client.close()


def test_t3_profile_selected_once_and_explicit_use_only_on_empty_conversation(tmp_path, monkeypatch):
    prepare(tmp_path)
    server = acp.Server(lambda _: None)
    monkeypatch.setattr(acp.Conversation, "models", lambda self, *, settings=None, discover=None: {
        self.ctl.agent.cfg["model"]: {"name": "Fixture", "efforts": []}})
    params = {"cwd": str(tmp_path), "mcpServers": [], "_meta": {"freehand/profileTask": "research"}}
    try:
        response = server.open(params, load=False)
        sid = response["sessionId"]
        assert response["_meta"]["freehand/modelProfile"]["target"] == target("demo/c")
        ctl = server.sessions[sid].ctl
        assert ctl.agent.cfg["model"] == "demo/c"
        reply = json.loads(localcommands.run(ctl, "model-lab", "use"))
        assert reply["target"] == target("demo/b") and ctl.agent.cfg["model"] == "demo/b"
        assert not ctl.agent.items and ctl.fresh
        ctl.fresh = False
        with pytest.raises(ValueError, match="before the first"):
            localcommands.run(ctl, "model-lab", "use research")
        model_lab.dispatch(tmp_path, "profile", {"primary": target("demo/d")})
        server.open({**params, "sessionId": sid}, load=True)
        assert server.sessions[sid].ctl.agent.cfg["model"] == "demo/b"
    finally:
        server.close()


def test_initial_choice_requires_exact_saved_name(tmp_path):
    prepare(tmp_path)
    with pytest.raises(WorkbenchError):
        model_lab.selection(tmp_path, "wrong")
    with pytest.raises(WorkbenchError):
        model_lab.selection(tmp_path, "research", explicit=True)
    assert model_lab.selection(tmp_path, explicit=True) is None
    assert model_lab.selection(None) is None
