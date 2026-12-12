"""Do not access providers for a busy ACP session."""
import pytest

from freehand import acp, session


def test_busy_load_does_not_start_catalog(tmp_path, monkeypatch):
    session.write_settings({"api_base": "http://127.0.0.1:1", "auth": "none", "model": "offline"})
    directory = session.create(tmp_path.resolve(), interactive=True)
    monkeypatch.setattr(acp.control.Controller, "locked_elsewhere", lambda _: True)
    monkeypatch.setattr(acp, "start_catalog", lambda *_: pytest.fail("busy session requested a catalog"))
    server = acp.Server(lambda _: None)
    with pytest.raises(acp.RpcError, match="another Freehand process"):
        server.open({"sessionId": directory.name, "cwd": str(tmp_path), "mcpServers": []}, load=True)
