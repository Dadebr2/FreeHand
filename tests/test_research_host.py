"""The web transports only dispatch explicitly typed reader actions."""
from types import SimpleNamespace

import pytest

from freehand import browser, research, session, usercommands
from freehand.runtime import osutil
from test_server import Client


@pytest.mark.parametrize("action", ["browser", "research"])
def test_reading_uses_current_session_but_never_posts_to_it(tmp_path, monkeypatch, action):
    session.set_trust(tmp_path, True)
    client = Client(tmp_path)
    try:
        ctl = client.hub.create(tmp_path)
        initial = list(ctl.agent.items)
        events, calls = [], []
        ctl.listeners.append(events.append)
        command = "/" + action + " inspect\nfixture"
        assert usercommands.expand(tmp_path, command) == command

        def respond(host, name, args):
            assert host is ctl and osutil.is_file_locked(osutil.session_lock_path(host.dir))
            calls.append((name, args))
            return "Synthetic result"

        monkeypatch.setattr(research, "command", respond)
        endpoint = f"/api/sessions/{ctl.dir.name}/message"
        assert client.request(endpoint, {"text": command, "mode": "queue"})[0] == 409
        assert client.request(endpoint, {"text": command})[0] == 200
        ctl.worker.join(60)
        assert not ctl.worker.is_alive()
        assert calls == [(action, "inspect\nfixture")]
        assert any("Synthetic result" in event.get("delta", "") for event in events)
        assert ctl.agent.items == initial and ctl.messages() == []
    finally:
        client.close()


def test_offline_commands_do_not_contact_the_network(monkeypatch):
    monkeypatch.setattr(browser, "read", lambda *_: pytest.fail("No site should be contacted."))
    assert "Browser page cleared." in research.command(SimpleNamespace(), "browser", "clear")
    assert "/research" in research.command(None, "research", "")
