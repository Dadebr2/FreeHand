"""Provider discovery and session switching without a live Freehand profile or model service."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading

import pytest

from freehand import connections, providercatalog, session
from freehand.control import Controller, ControlError
from freehand.runtime import providers
from freehand.runtime.agent import Agent


@pytest.fixture(autouse=True)
def profile(tmp_path, monkeypatch):
    monkeypatch.setenv("FREEHAND_HOME", str(tmp_path / "profile"))
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("TEST_PROVIDER_KEY", "fixture-key")


@pytest.fixture
def catalog():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            self.server.requests.append((self.path, self.headers.get("Authorization")))
            self.send_response(self.server.status)
            self.end_headers()
            self.wfile.write(json.dumps(self.server.payload).encode())

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.status = 200
        server.requests = []
        server.payload = {"data": [
            {"id": "fixture/long", "name": "Long context", "context_length": 200_000, "max_output_tokens": 9000,
             "supported_reasoning_efforts": [{"effort": "medium"}, {"effort": "xhigh"}, {"effort": "invalid"}]},
            {"id": "fixture/small", "max_model_len": 1000, "top_provider": {"max_completion_tokens": 128},
             "reasoning_efforts": ["low"]},
            {"id": "fixture/fixed", "reasoning_efforts": []},
            {"id": "fixture/unknown", "context_length": 4000},
        ]}
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server, f"http://127.0.0.1:{server.server_port}/v1"
        finally:
            server.shutdown()
            thread.join()


def test_catalog_replaces_cache_and_keeps_last_valid_snapshot(catalog):
    server, url = catalog
    cfg = {"connection_id": "fixture", "provider": providers.RESPONSES, "api_base": url,
           "api_key_env": "TEST_PROVIDER_KEY", "model": "fixture/long"}
    assert providercatalog.cached_models(cfg) is None
    first = connections.model_catalog(cfg)
    assert first["source"] == "live"
    assert first["models"][0] == {"id": "fixture/long", "name": "Long context", "efforts": ["medium", "xhigh"],
                                  "context_window": 200_000, "max_output_tokens": 9000}
    assert session.model_efforts(cfg, "fixture/fixed") == []
    assert connections.model_catalog(cfg) == {**first, "source": "cache"}
    assert server.requests == [("/v1/models", "Bearer fixture-key")]

    server.payload = {"data": [{"unexpected": "shape"}]}
    assert connections.model_catalog(cfg, refresh=True) == {**first, "source": "cache"}
    server.payload = {"data": [{"id": "fixture/new", "context_length": 3000}]}
    assert [row["id"] for row in connections.model_catalog(cfg, refresh=True)["models"]] == ["fixture/new"]
    server.status = 503
    assert list(providercatalog.cached_models(cfg)) == ["fixture/new"]
    assert connections.model_catalog(cfg, refresh=True)["source"] == "cache"
    assert connections.model_catalog({**cfg, "connection_id": "another"})["source"] == "fallback"
    assert connections.model_catalog({**cfg, "api_base": url + "/different"})["source"] == "fallback"

    server.status, server.payload = 200, {"data": []}
    assert connections.model_catalog(cfg, refresh=True) == {"models": [], "current": "fixture/long", "source": "live"}
    assert providercatalog.cached_models(cfg) == {}


def test_switch_preserves_visible_history_and_scopes_model_limits(tmp_path, catalog):
    server, url = catalog
    cfg = {"provider": providers.RESPONSES, "api_base": url, "auth": "none", "model": "fixture/long",
           "model_options": {"fixture/long": {"context_window": 180_000}}, "request_extra": {"custom": True}}
    chat = {"provider": providers.CHAT, "api_base": url, "auth": "none", "model": "fixture/small"}
    session.write_settings({**cfg, "active_connection": "responses", "connections": {
        "responses": {"name": "Fixture Responses", "config": cfg}, "chat": {"name": "Fixture Chat", "config": chat},
    }})
    defaults = session.settings_path().read_bytes()
    dirname = session.create(tmp_path, interactive=True, project=False)
    ctl = Controller(dirname, tmp_path)
    try:
        assert ctl.model_catalog()["models"][0]["context_window"] == 180_000
        assert ctl.model_catalog("chat")["models"][0]["context_window"] == 200_000
        assert server.requests == [("/v1/models", None), ("/v1/models", None)]
        agent = ctl.agent
        agent.items = [agent.provider.user([{"type": "input_text", "text": "fixture question"}]),
                       {"type": "function_call", "call_id": "call_1", "name": "bash", "arguments": "{}"},
                       {"type": "function_call_output", "call_id": "call_1", "output": "fixture output"}]
        agent.meta["last_context_tokens"] = 2500
        agent.save_transcript()
        agent.save_meta()
        observer = Agent(dirname)
        observer.start()
        messages = dirname / "messages.json"
        messages.write_text('[{"text":"fixture question"}]', encoding="utf-8")
        recorded = messages.read_bytes()

        with pytest.raises(ControlError, match="takes the effort"):
            ctl.switch_connection("chat", reasoning_effort="xhigh")
        assert ctl.state()["connection"] == "responses"
        ctl.busy = True
        with pytest.raises(ControlError, match="must be idle"):
            ctl.switch_connection("chat")
        ctl.busy = False

        result = ctl.switch_connection("chat", reasoning_effort="low")
        assert (result["connection"], result["provider"], result["model"]) == ("chat", providers.CHAT, "fixture/small")
        assert result["efforts"] == ["low"]
        assert result["context_warning"]["context_tokens"] == 2500
        assert result["context_warning"]["context_window"] == 1000
        assert agent.cfg["max_output_tokens"] == 128
        assert agent.provider.body(agent)["reasoning_effort"] == "low"
        assert not agent.cfg.get("request_extra")
        assert agent.items[0]["role"] == "user"
        assert any(row.get("role") == "tool" and row.get("tool_call_id") == "call_1" for row in agent.items)
        assert messages.read_bytes() == recorded
        assert session.settings_path().read_bytes() == defaults
        assert observer.sync() and observer.provider.name == providers.CHAT
        assert observer.items == agent.items

        state = ctl.switch_connection("responses", reasoning_effort="medium")
        assert state["context_warning"] is None
        assert agent.cfg["context_window"] == 180_000
        assert agent.cfg["max_output_tokens"] == 9000
        assert agent.provider.body(agent, False)["reasoning"]["effort"] == "medium"
        assert any(row.get("type") == "function_call_output" and row.get("call_id") == "call_1" for row in agent.items)
        state = ctl.set_model("fixture/small")
        assert state["reasoning_effort"] == "low"
        assert state["context_window"] == 1000
        assert agent.cfg["max_output_tokens"] == 128
        assert agent.provider.body(agent, False)["reasoning"]["effort"] == "low"
        state = ctl.set_model("fixture/fixed")
        assert state["efforts"] == []
        assert "reasoning" not in agent.provider.body(agent, False)
        assert observer.sync() and observer.provider.name == providers.RESPONSES
        assert observer.cfg["model"] == "fixture/fixed"
        assert session.settings_path().read_bytes() == defaults
    finally:
        ctl.closed = True


def test_opencodex_effort_objects_and_opt_out():
    levels = [{"value": x} for x in ["high", "minimal", "ultra", "not_supported"]]
    catalog = providercatalog._rows({"data": [
        {"id": "one", "reasoning_efforts": levels},
        {"id": "two", "capabilities": {"reasoning_effort": levels}},
        {"id": "three", "supports_reasoning_effort": False, "reasoning_efforts": levels},
        {"id": "four"},
        {"id": "five", "capabilities": {"supports_reasoning_effort": False}, "reasoning_efforts": levels},
        {"id": "six", "reasoning_efforts": ["not_supported"]},
    ]})
    for key in ("one", "two"):
        assert catalog[key]["efforts"] == ["minimal", "high", "ultra"]
    assert catalog["three"]["efforts"] == [] and catalog["five"]["efforts"] == []
    assert catalog["six"]["efforts"] == []
    assert "efforts" not in catalog["four"]
    assert providercatalog._rows({"data": [{"id": "one", "reasoning_efforts": levels},
                                           {"id": "four", "context_length": 4000}]}, cached=True)["four"].get("efforts") is None


def test_acp_connection_select_is_session_scoped(tmp_path, catalog):
    from freehand import acp

    _, url = catalog
    cfg = {"provider": providers.RESPONSES, "api_base": url, "auth": "none", "model": "fixture/long"}
    chat = {**cfg, "provider": providers.CHAT, "model": "fixture/small"}
    session.write_settings({**cfg, "active_connection": "a", "connections": {
        "a": {"name": "Responses", "config": cfg}, "b": {"name": "Chat", "config": chat},
    }})
    defaults = session.settings_path().read_bytes()
    ctl = Controller(session.create(tmp_path, interactive=True, project=False), tmp_path)
    try:
        conv = acp.Conversation(ctl, None, lambda _: None)
        with pytest.raises(acp.RpcError):
            conv.choose("connection", "unknown")
        selected = {option["id"]: option["currentValue"] for option in conv.choose("connection", "b")}
        assert selected == {"model": "fixture/small", "connection": "b", "reasoning_effort": "low"}
        assert ctl.agent.provider.name == providers.CHAT
        assert session.settings_path().read_bytes() == defaults
    finally:
        ctl.closed = True


def test_unadvertised_model_falls_back_without_inheriting_peer_efforts(catalog):
    from freehand import ui
    from freehand.runtime import catalogprovider
    from test_provider_conformance import _dummy_agent

    server, url = catalog
    cfg = {"connection_id": "fixture", "provider": providers.RESPONSES, "api_base": url,
           "api_key_env": "TEST_PROVIDER_KEY", "model": "fixture/fixed", "reasoning_effort": "xhigh"}
    assert providercatalog.cached_models(cfg) is None
    assert connections.model_catalog(cfg, refresh=True)["source"] == "live"
    rows = providercatalog.cached_models(cfg)
    assert rows is not None
    assert rows["fixture/long"]["efforts"] == ["medium", "xhigh"]
    assert rows["fixture/fixed"]["efforts"] == []
    assert "efforts" not in rows["fixture/unknown"]
    assert providercatalog.cached_models(cfg)["fixture/unknown"].get("efforts") is None
    reply = ui.models_reply(cfg)
    assert reply["efforts"] == {"fixture/long": ["medium", "xhigh"], "fixture/small": ["low"],
                                "fixture/fixed": [], "fixture/unknown": list(ui.EFFORTS)}
    fixed = connections.select_model(cfg, "fixture/fixed")
    assert fixed["catalog_efforts"] == []
    unknown = connections.select_model(fixed, "fixture/unknown")
    assert unknown["catalog_efforts"] is None
    agent = _dummy_agent("fixture/unknown", url, effort="xhigh")
    agent.cfg.update(unknown)
    body = catalogprovider.Responses().body(agent, False)
    assert body["reasoning"]["effort"] == "xhigh"
