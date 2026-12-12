"""Exercise the isolated Insights panel and summary API over authenticated loopback."""
import time

import pytest
import test_web_e2e

from browser_ui import click, key
from freehand import insights, server, session
from freehand.runtime.calltrace import Trace, trace_dir
from test_insights import session as fixture_session
from test_server import Client

chrome_page = test_web_e2e.chrome_page


@pytest.fixture
def insights_client(tmp_path, isolated_home, monkeypatch):
    root = session.sessions_dir()
    path = fixture_session(root, "insights-fixture", [{"ts": time.time(), "input_tokens": 500, "output_tokens": 20,
                                                       "cached_tokens": 400, "latency_s": 2, "cost_usd": 0.1}])
    Trace(trace_dir(path)).edit(1, "mid-turn", [{"role": "user", "content": "old fixture"}],
                                [{"role": "user", "content": "<b>new fixture</b>"}])
    original = server.Handler.get

    def fixture_get(handler, uri, query):
        if uri == "/api/insights":
            return handler.json(insights.dashboard(root, days=query.get("days")))
        parts = uri.strip("/").split("/")
        if len(parts) == 4 and parts[:2] == ["api", "sessions"] and parts[3] == "insights":
            directory = insights.session_dir(root, parts[2])
            if directory is None:
                raise server.ApiError(404, "No such session.")
            return handler.json(insights.summarize(directory, edit=query.get("edit")))
        return original(handler, uri, query)

    monkeypatch.setattr(server.Handler, "get", fixture_get)
    html = b'''<!doctype html><html><head><script src="/auth.js"></script>
      <link rel="stylesheet" href="/app.css"><link rel="stylesheet" href="/insights.css">
      <script defer src="/insights.js"></script></head>
      <body><main id="app"><div><button type="button" id="dashboard">Dashboard</button>
      <div id="insights-context" hidden></div></div></main></body>
      </html>'''
    monkeypatch.setitem(server.STATIC, "/", (html, "text/html; charset=utf-8"))
    client = Client(tmp_path / "server")
    try:
        yield client
    finally:
        client.close()


def test_context_meter_edits_and_dashboard(insights_client, chrome_page):
    client, page = insights_client, chrome_page
    routes = ("/api/insights?days=7", "/api/sessions/insights-fixture/insights?edit=1")
    for route in routes:
        assert client.request(route, token=False)[0] == 403
        assert client.request(route)[0] == 200
    assert client.request("/api/sessions/missing/insights")[0] == 404
    page.navigate(server.address(client.httpd, client.hub))
    page.wait_for("Boolean(window.FreehandInsights)")
    page.eval('''window.insightsGet = async path => {
      const response = await fetch(path, {headers: freehandAuthHeaders()});
      if (!response.ok) throw new Error('request failed');
      return response.json();
    };
    document.querySelector('#dashboard').onclick = () => FreehandInsights.openDashboard(insightsGet);
    FreehandInsights.update('insights-fixture', {context_tokens: 1700, context_window: 2000}, insightsGet);''')
    assert page.eval("document.querySelector('.ins-rail').value") == 0.85
    assert page.eval("document.querySelector('.ins-meter').classList.contains('ins-near-limit')")
    assert "85%" in page.eval("document.querySelector('.ins-meter').getAttribute('aria-label')")
    click(page, ".ins-meter")
    page.wait_for("document.querySelector('.ins-figures')?.textContent.includes('10 tok/s')")
    click(page, ".ins-edit")
    page.wait_for("document.querySelector('.ins-added pre')?.textContent === '<b>new fixture</b>'")
    assert not page.eval("Boolean(document.querySelector('.ins-added pre b'))")
    assert page.eval("document.querySelector('.ins-removed pre').textContent") == "old fixture"
    key(page, "Escape")
    page.wait_for("!document.querySelector('.ins-dialog').open")
    assert page.eval("document.activeElement.classList.contains('ins-meter')")
    page.eval("FreehandInsights.update(null, null, insightsGet)")
    assert page.eval("document.querySelector('#insights-context').hidden")
    click(page, "#dashboard")
    page.wait_for("document.querySelector('.ins-table tbody')?.textContent.includes('fixture-model')")
    page.eval('''const range = document.querySelector('.ins-select');
      range.value = '30'; range.dispatchEvent(new Event('change'));''')
    page.wait_for("document.querySelector('.ins-select')?.value === '30' && !!document.querySelector('.ins-table')")
    assert not page.exceptions
