import json

from freehand import insights
from freehand.runtime.calltrace import Trace, trace_dir


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def session(root, name, calls=(), **meta):
    directory = root / name
    write(directory / "session.json", {"id": name})
    write(directory / "config.json", {"model": "fixture-model", "context_window": 2000, "api_key": "never-return"})
    write(directory / ".state" / "meta.json", meta)
    journal = directory / "log" / "journal.jsonl"
    journal.parent.mkdir()
    journal.write_text("\n".join(json.dumps({"kind": "model_call", **call}) for call in calls)
                       + '\n{"unclosed"\n[]\n', encoding="utf-8")
    return directory


def test_summary_uses_persisted_totals_and_only_timed_user_calls(tmp_path):
    path = session(tmp_path, "session", [
        {"output_tokens": 20, "latency_s": 2, "cost_usd": 0.0005},
        {"output_tokens": 40, "latency_s": 1},
        {"output_tokens": 100, "latency_s": 1, "purpose": "compaction"},
        {"output_tokens": 15, "latency_s": 0},
    ], model_calls=4, last_context_tokens=1000, input_tokens=500, cached_tokens=300, cache_write_tokens=40,
        output_tokens=175, cost_usd=0.0005, cost_known=False)
    data = insights.summarize(path)
    assert data["context"] == {"used_tokens": 1000, "window_tokens": 2000, "share": 0.5}
    usage = data["usage"]
    assert (usage["model_calls"], usage["output_tokens"], usage["cache_hit_rate"]) == (4, 175, 0.6)
    assert usage["timed_calls"] == 2
    assert (usage["output_tokens_per_second"], usage["last_output_tokens_per_second"]) == (20, 40)
    assert usage["cost_usd"] == 0.0005 and not usage["cost_complete"]
    plain = insights.format_summary(data)
    assert "1,000 / 2,000 tokens" in plain and "0.000500 USD (partial)" in plain
    assert "20.0 tok/s" in plain and "never-return" not in json.dumps(data)


def test_empty_sessions_and_unpriced_data_do_not_imply_zero_cost(tmp_path):
    empty = insights.summarize(tmp_path / "missing")
    assert empty["usage"]["cost_usd"] is None and empty["usage"]["cache_hit_rate"] is None
    assert empty["context"]["share"] is None and empty["edit_count"] == 0
    assert "unavailable" in insights.format_summary(empty)
    path = session(tmp_path, "local", [{"input_tokens": 300, "output_tokens": 10}],
                   model_calls=1, input_tokens=300, output_tokens=10, cost_usd=0, cost_known=False)
    assert insights.summarize(path)["usage"]["cost_usd"] is None
    assert insights.session_dir(tmp_path, "local") == path.resolve()
    assert insights.session_dir(tmp_path, "../local") is None
    assert insights.session_dir(tmp_path, "local:stream") is None


def test_edits_load_only_selected_previews_without_raw_trace_payloads(tmp_path):
    path = session(tmp_path / "sessions", "session")
    trace = Trace(trace_dir(path))
    response_text = {"role": "assistant", "content": [{"type": "output_text", "text": "a" * 610},
                                                      {"type": "input_image", "image_url": "image-bytes"}]}
    tool_call = {"type": "function_call", "arguments": "tool-arguments"}
    summary = {"role": "user", "content": "<script>literal</script>"}
    trace.edit(2, "mid-turn", [response_text, tool_call], [summary])
    trace.edit(3, "between turns", [summary], [])
    overview = insights.summarize(path)
    assert [row["id"] for row in overview["edits"]] == [2, 1]
    assert overview["edit"] is None
    detailed = insights.summarize(path, edit="1")
    edit = detailed["edit"]
    assert (edit["after"], edit["removed"], edit["added"]) == (1, 2, 1)
    assert edit["removed_items"] == [{"kind": "assistant", "text": "a" * 600, "clipped": True},
                                     {"kind": "function_call", "text": "", "clipped": False}]
    assert edit["added_items"] == [{"kind": "user", "text": "<script>literal</script>", "clipped": False}]
    wire = json.dumps(detailed)
    assert "image-bytes" not in wire and "tool-arguments" not in wire
    assert "literal" not in insights.format_summary(detailed)
    assert insights.summarize(path, edit=9)["edit"] is None


def test_dashboard_uses_call_timestamps_and_weighted_metrics(tmp_path):
    now = 100 * 86400
    old = {"input_tokens": 700, "output_tokens": 1, "ts": now - 8 * 86400}
    recent = {"input_tokens": 20, "cached_tokens": 10, "output_tokens": 30, "latency_s": 1, "ts": now - 1,
              "cost_usd": 0.000001}
    other = {"input_tokens": 80, "output_tokens": 10, "latency_s": 7, "ts": now - 2}
    session(tmp_path, "one", [old, recent])
    session(tmp_path, "two", [other])
    session(tmp_path, "empty")
    result = insights.dashboard(tmp_path, now=now)
    assert result["sessions"] == 2 and result["usage"]["model_calls"] == 2
    assert result["usage"]["cache_hit_rate"] == 0.1 and result["usage"]["output_tokens_per_second"] == 5
    assert result["usage"]["cost_usd"] == 0.000001 and not result["usage"]["cost_complete"]
    assert [row["id"] for row in result["rows"]] == ["two", "one"]
    assert insights.dashboard(tmp_path, days="30", now=now)["usage"]["input_tokens"] == 800
    assert insights.dashboard(tmp_path, days="0", now=now)["usage"]["model_calls"] == 3
