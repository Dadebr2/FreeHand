"""ACP startup ordering without relying on wall clock timings."""
import threading

import pytest

from freehand import acp, acp_mcp, providercatalog, session


@pytest.mark.parametrize("load", [False, True])
def test_settings_read_overlaps_acp_lease(tmp_path, monkeypatch, load):
    session.write_settings({"api_base": "http://127.0.0.1:1", "auth": "none", "model": "offline"})
    directory = session.create(tmp_path.resolve(), interactive=True)
    monkeypatch.setattr(session, "create", lambda *args, **kwargs: directory)
    settings_started = threading.Event()
    lease_started = threading.Event()
    read_settings = session.read_settings
    broker = acp_mcp.Broker

    def read():
        settings_started.set()
        assert lease_started.wait(5)
        return read_settings()

    def acquire(*args):
        lease_started.set()
        assert settings_started.wait(5), "settings should be read while the ACP lease is being acquired"
        return broker(*args)

    monkeypatch.setattr(session, "read_settings", read)
    monkeypatch.setattr(acp_mcp, "Broker", acquire)
    monkeypatch.setattr(providercatalog, "_fetch", lambda _: {"dynamic": {"id": "dynamic", "name": "Dynamic"}})
    server = acp.Server(lambda _: None)
    try:
        result = server.open({"sessionId": directory.name, "cwd": str(tmp_path), "mcpServers": []}, load=load)
        assert [model["modelId"] for model in result["models"]["availableModels"]] == ["offline", "dynamic"]
    finally:
        server.close()


def test_busy_load_does_not_start_catalog(tmp_path, monkeypatch):
    session.write_settings({"api_base": "http://127.0.0.1:1", "auth": "none", "model": "offline"})
    directory = session.create(tmp_path.resolve(), interactive=True)
    monkeypatch.setattr(acp.control.Controller, "locked_elsewhere", lambda _: True)
    monkeypatch.setattr(acp, "start_catalog", lambda *_: pytest.fail("busy session requested a catalog"))
    server = acp.Server(lambda _: None)
    with pytest.raises(acp.RpcError, match="another Freehand process"):
        server.open({"sessionId": directory.name, "cwd": str(tmp_path), "mcpServers": []}, load=True)
