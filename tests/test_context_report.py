from contextlib import nullcontext
from types import SimpleNamespace

from freehand import context_report, localcommands


def test_budget_splits_tools_skills_and_notes_without_excerpts():
    agent = SimpleNamespace(items=[
        {"role": "user", "content": [{"text": "<context><skills>secret</skills><saved_notes>note</saved_notes>"
                                             "<mcp_servers>names</mcp_servers></context>Request"}]},
        {"type": "function_call_output", "output": "x" * 400},
        {"role": "assistant", "content": [{"type": "tool_use", "input": {"text": "x" * 200}}]},
        {"role": "tool", "content": "x" * 200},
    ], tools=[], prompt="prompt", meta={"last_context_tokens": 123}, cfg={"context_window": 48000})
    counts = context_report.breakdown(agent.items)
    assert all(counts[k] > 0 for k in ("Memória", "Mensagens", "Skills", "MCP"))
    assert counts["Ferramentas"] >= 200
    reply = localcommands.run(SimpleNamespace(agent=agent), *localcommands.parse("/budget"))
    assert "secret" not in reply and "123 tokens" in reply and "48000" in reply


def test_doctor_is_local_by_default_and_marks_stale_results(tmp_path, monkeypatch):
    catalog = context_report.providercatalog
    calls = []
    monkeypatch.setattr(catalog, "endpoint", lambda cfg: True)
    monkeypatch.setattr(catalog, "cached_models", lambda cfg: {"not-for-output": {}})
    monkeypatch.setattr(catalog, "discover", lambda cfg, refresh: calls.append(refresh) or ({}, "cache"))
    monkeypatch.setattr(context_report.session, "credentials_problem", lambda cfg: "not-for-output")
    ctl = SimpleNamespace(cwd=tmp_path, agent=SimpleNamespace(cfg={"model": "not-for-output"}))
    reply = localcommands.run(ctl, *localcommands.parse("/doctor"))
    assert "1 em cache" in reply and not calls and "not-for-output" not in reply
    assert "sem resposta" in localcommands.run(ctl, *localcommands.parse("/doctor --live"))
    assert calls == [True]


def test_explicit_summary_reuses_runtime_under_lock(monkeypatch):
    events = []
    agent = SimpleNamespace(_session_lock=nullcontext, sync=lambda: events.append("sync"),
                            compact_context=lambda force: events.append(force) or True)
    counts = iter([200, 50])
    monkeypatch.setattr(context_report.compaction, "context_tokens", lambda a: next(counts))
    result = localcommands.run(SimpleNamespace(agent=agent), *localcommands.parse("/compact"))
    assert events == ["sync", True]
    assert "200 → 50" in result
