"""Saved MCP OAuth routes and explicit-only skill creation via the authenticated host."""
import json

from freehand import localcommands, mcp, session, usercommands
from test_extensions import markdown
from test_server import Client


def test_authorization_uses_only_saved_server_and_forgets_replaced_credentials(tmp_path, monkeypatch):
    client = Client(tmp_path)
    try:
        path = "/api/mcp/oauth"
        data = {"name": "tools", "action": "status", "url": "https://unrelated.example"}
        assert client.request(path, data, token=False)[0] in (401, 403)
        assert client.request(path, data)[0] == 404
        spec = {"name": "tools", "url": "https://tools.example/mcp", "oauth": {"client_id": "fixture"}}
        assert client.request("/api/mcp", {**spec, "url": "http://tools.example"})[0] == 400
        assert client.request("/api/mcp", {**spec, "pairs": {"Cookie": "example"}})[0] == 400
        code, settings = client.request("/api/mcp", spec)
        assert code == 200 and settings["mcp"][0]["oauth"] is True
        called = []

        def fake(name, row, action):
            called.append((name, row, action))
            return {"state": "sign_in_required"}

        monkeypatch.setattr(mcp, "oauth_action", fake)
        assert client.request(path, data) == (200, {"state": "sign_in_required"})
        assert called[0][1]["url"] == spec["url"]
        assert client.request("/api/mcp", {"name": "tools", "url": spec["url"]})[0] == 200
        assert session.read_settings()["mcp_servers"]["tools"]["oauth"] == spec["oauth"]
        assert len(called) == 1
        assert client.request("/api/mcp", {**spec, "url": "https://other.example/mcp"})[0] == 200
        assert called[1] == ("tools", called[0][1], "sign-out")
        assert client.request("/api/mcp", {"name": "tools", "remove": True})[0] == 200
        assert len(called) == 3 and called[2][2] == "sign-out"
        assert client.request(path, data)[0] == 404
    finally:
        client.close()


def test_private_skill_from_desktop_visible_only_when_invoked_in_acp(tmp_path):
    session.set_trust(tmp_path, True)
    client = Client(tmp_path)
    try:
        sid = client.request("/api/sessions", {})[1]["id"]
        ctl = client.hub.controller(sid)
        path = f"/api/sessions/{sid}/extensions"
        draft = {"alias": "fixture", "content": markdown(), "revision": ""}
        assert client.request(path, {"action": "list"}, token=False)[0] in (401, 403)
        status, receipt = client.request(path, {"action": "preview", **draft})
        assert status == 200 and receipt["impact"]["context_delta"] == 0
        request = {"action": "save", **draft, "preview": receipt["preview"]}
        assert client.request(path, request)[0] == 200
        assert client.request(path, request)[0] == 409
        assert "Synthetic example" not in session.context_block(tmp_path, project=True, mcp_names=[])
        assert "SKILL.md" in usercommands.expand(tmp_path, "/fixture")
        assert json.loads(localcommands.run(ctl, "extensions", "list"))["skills"][0]["alias"] == "fixture"
    finally:
        client.close()
