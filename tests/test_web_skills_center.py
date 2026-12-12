"""Exercise the standalone panel through Freehand's authenticated HTTP dispatch."""
import pytest
import test_web_e2e as e2e

from freehand import server
from freehand.skills_center import SkillsCenter, SkillsCenterError
from test_server import Client
from test_skills_center import skill_at

API = "/api/skills-center"
chrome_page = e2e.chrome_page


@pytest.fixture
def center_page(tmp_path, isolated_home, monkeypatch):
    rows = [skill_at(tmp_path / "codex", f"fixture-{i:02}", f"fixture-{i:02}")[0] for i in range(26)]
    rows[-1]["description"] = "Find this fixture <b>as text</b>"
    center = SkillsCenter(isolated_home, lambda: (rows, 0), reserved=server.PAGE_COMMANDS)
    get, post = server.Handler.get, server.Handler.post

    def fixture_get(handler, path, query):
        if path == API:
            return handler.json(center.list())
        return get(handler, path, query)

    def fixture_post(handler, parts, data):
        if parts == ["api", "skills-center"]:
            try:
                return center.apply(data)
            except SkillsCenterError as exc:
                raise server.ApiError(exc.status, str(exc), code="skills_center") from None
        return post(handler, parts, data)

    monkeypatch.setattr(server.Handler, "get", fixture_get)
    monkeypatch.setattr(server.Handler, "post", fixture_post)
    page_html = b'''<!doctype html><html><head><script src="/auth.js"></script>
        <link rel="stylesheet" href="/app.css"><link rel="stylesheet" href="/skills-center.css">
        <script defer src="/skills-center.js"></script></head><body><main id="app"></main></body></html>'''
    monkeypatch.setitem(server.STATIC, "/", (page_html, "text/html; charset=utf-8"))
    client = Client(tmp_path / "server")
    try:
        yield client, center
    finally:
        client.close()


def test_search_activation_and_sync_over_loopback(center_page, chrome_page, tmp_path):
    client, center = center_page
    page = chrome_page
    assert client.request(API, token=False)[0] == 403
    assert client.request(API, {"action": "scan"}, token=False)[0] == 403
    assert client.request(API, {"action": "invalid"})[0] == 400
    assert not center.state.exists()
    page.navigate(server.address(client.httpd, client.hub))
    page.wait_for("Boolean(window.SkillsCenter)")
    page.eval('''SkillsCenter.mount(document.querySelector('main'), async (path, body) => {
      const headers = { ...freehandAuthHeaders(), 'Content-Type': 'application/json' };
      const response = await fetch(path, body ? { method: 'POST', headers, body: JSON.stringify(body) } : { headers });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error);
      return data;
    });''')
    page.wait_for("!document.querySelector('.skills-center').hasAttribute('aria-busy')")
    assert not center.state.exists()
    page.eval("document.querySelector('.skills-center button').click()")
    page.wait_for("document.querySelectorAll('.skills-center-row').length === 25")
    assert not center.root.exists()
    page.eval('''const search = document.querySelector('.skills-center input[type="search"]');
      search.value = 'find fixture'; search.dispatchEvent(new Event('input'));''')
    assert page.eval("document.querySelectorAll('.skills-center-row').length") == 1
    assert page.eval("document.querySelector('.skills-center-row p').textContent").endswith("<b>as text</b>")
    assert not page.eval("Boolean(document.querySelector('.skills-center-row b'))")
    page.eval('''document.querySelector('.skills-center-row input').value = 'fixture-alias';
      document.querySelector('.skills-center-row button').click();''')
    page.wait_for("document.querySelector('.skills-center-row code')?.textContent === '/fixture-alias'")
    target = center.root / "fixture-alias" / "SKILL.md"
    assert target.exists()
    source = tmp_path / "codex" / "fixture-25" / "SKILL.md"
    source.write_bytes(source.read_bytes() + b"Synced fixture\n")
    page.eval("document.querySelector('.skills-center-row button').click()")
    page.wait_for("!document.querySelector('.skills-center').hasAttribute('aria-busy')")
    assert b"Synced fixture" in target.read_bytes()
    assert not page.eval("document.querySelector('.skills-center [role=alert]').textContent")
    assert not page.exceptions
