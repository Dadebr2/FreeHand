from types import SimpleNamespace
import contextlib
import threading

import pytest

from freehand import browser_agent


def controller():
    return SimpleNamespace(agent=SimpleNamespace(_session_lock=contextlib.nullcontext), busy=False,
                           closed=False, lock=threading.RLock())


@pytest.mark.parametrize("choice", ['["https://example.org/"]', '[0]', '[true]', '[3]', '{}', 'bad'])
def test_reject_foreign_navigation(choice, monkeypatch):
    ctl = controller()
    monkeypatch.setattr(browser_agent.research_model, "synthesize", lambda *_: choice)
    with pytest.raises(ValueError):
        browser_agent.decide(ctl, dict(mode="choose", task="Go", pages=["A"], links=["B"]))
    assert ctl._browser_stop is None


def test_browser_stops_and_does_not_share_chat_tools(monkeypatch):
    ctl = controller()

    def model(request, system, payload):
        assert not request.stopping and not hasattr(request, "tools")
        ctl._browser_stop.set()
        assert request.stopping
        return "[1, 1]"

    monkeypatch.setattr(browser_agent.research_model, "synthesize", model)
    assert browser_agent.decide(ctl, dict(mode="choose", task="Go", pages=["A"], links=["B"])) == {"order": [1]}
    ctl.busy = True
    with pytest.raises(ValueError):
        browser_agent.decide(ctl, dict(mode="report", task="Go", pages=["A"]))
