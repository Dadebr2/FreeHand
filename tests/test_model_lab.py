from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from time import monotonic

import pytest

from freehand import connections, model_lab, model_lab_commands, model_lab_transport, session
from freehand.runtime import auth
from freehand.workbench import WorkbenchError


def target(model, effort=None, connection="current"):
    return {"connection": connection, "model": model, **({"effort": effort} if effort else {})}


def settings(base, *, provider="openai-responses", **extra):
    session.write_settings({"provider": provider, "api_base": base, "auth": "none", "model": "demo/a", **extra})


@contextmanager
def loopback(answer):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def handle_request(self):
            size = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(size)) if size else None
            requests.append((self.path, payload, self.headers.get("Authorization")))
            code, data, headers = answer(self.path, payload)
            raw = json.dumps(data).encode()
            self.send_response(code)
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        do_GET = do_POST = handle_request

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{httpd.server_port}/v1", requests
        finally:
            httpd.shutdown()
            thread.join()


def response(text="OK"):
    return {"status": "completed", "output": [{"type": "message", "role": "assistant", "content": [
        {"type": "output_text", "text": text}]}], "usage": {"input_tokens": 31, "output_tokens": 1}}


def test_dynamic_effort_and_bounded_probe(tmp_path):
    def answer(path, payload):
        if path.endswith("/models"):
            return 200, {"data": [{"id": "demo/a", "context_window": 444_444, "efforts": ["low", "medium"]},
                                  {"id": "demo/b", "efforts": []}]}, {}
        return 200, response(), {}

    with loopback(answer) as (base, seen):
        settings(base, request_extra={"tools": [{"type": "web_search"}], "store": True, "max_output_tokens": 9999})
        rows = model_lab.dispatch(tmp_path, "catalog", {"connection": "current", "refresh": True})
        assert rows["source"] == "live" and rows["models"][0]["efforts"] == ["low", "medium"]
        with pytest.raises(WorkbenchError, match="does not offer"):
            model_lab.dispatch(tmp_path, "probe", {"target": target("demo/b", "high"), "confirm": True})
        with pytest.raises(WorkbenchError, match="Confirm"):
            model_lab.dispatch(tmp_path, "probe", {"target": target("demo/a")})
        probe_request = {"target": target("demo/a", "medium"), "confirm": True}
        [probe] = model_lab.dispatch(tmp_path, "probe", probe_request)["items"]
        assert probe["status"] == "ok" and probe["latency_ms"] is not None
        assert probe["input_tokens"] == 31 and probe["context_window"] == 444_444 and "text" not in probe
        inputs = [{"role": "user", "content": [{"type": "input_text", "text": model_lab.PROBE_PROMPT}]}]
        assert seen[-1] == ("/v1/responses", {"model": "demo/a", "input": inputs, "store": False,
                                             "stream": False, "max_output_tokens": 256,
                                             "reasoning": {"effort": "medium"}}, None)


def test_comparison_is_concurrent_and_does_not_follow_redirect(tmp_path):
    barrier = threading.Barrier(2, timeout=12)

    def answer(path, payload):
        if path != "/v1/responses":
            pytest.fail("unexpected request")
        barrier.wait()
        if payload["model"] == "demo/b":
            return 307, {}, {"Location": "/forbidden"}
        return 200, response("<strong>Plain text</strong>"), {}

    with loopback(answer) as (base, seen):
        settings(base)
        result = model_lab.dispatch(tmp_path, "compare", {"targets": [target("demo/a"), target("demo/b")],
                                                          "prompt": "only this", "confirm": True})
        left, right = result["items"]
        assert left["text"] == "<strong>Plain text</strong>" and left["status"] == "ok"
        assert right["status"] == "http_error" and right["http_status"] == 307
        inputs = [{"role": "user", "content": [{"type": "input_text", "text": "only this"}]}]
        assert len(seen) == 2 and all(item[1]["input"] == inputs for item in seen)
        assert not (auth.home() / "sessions").exists()


def test_chat_route_uses_chat_shape_and_only_provider_counts(tmp_path):
    def answer(_, payload):
        return 200, {"choices": [{"message": {"content": "Chat reply"}}], "usage": {"prompt_tokens": 9}}, {}

    with loopback(answer) as (base, seen):
        from freehand.runtime import providers
        settings(base, provider=providers.CHAT)
        [row] = model_lab.dispatch(tmp_path, "probe", {"target": target("demo/a"), "confirm": True})["items"]
        assert row["status"] == "ok" and row["input_tokens"] == 9 and row["output_tokens"] is None
        assert seen[0][0] == "/v1/chat/completions"
        assert seen[0][1]["messages"] == [{"role": "user", "content": model_lab.PROBE_PROMPT}]


def test_deadline_returns_without_waiting_for_a_stalled_transport(tmp_path, monkeypatch):
    settings("http://127.0.0.1:1/v1")
    cfg = connections.picker_config("current", tmp_path, model="demo/a")
    began, release, exited = threading.Event(), threading.Event(), threading.Event()

    def blocked(*_):
        began.set()
        release.wait(16)
        exited.set()
        return {"status": "ok", "text": "late"}

    monkeypatch.setattr(model_lab_transport, "DEADLINE_S", 4.0)
    monkeypatch.setattr(model_lab_transport, "_exchange", blocked)
    start = monotonic()
    try:
        [row] = model_lab_transport.run_requests([(target("demo/a"), cfg)], "just this", show_text=True)
        assert began.is_set() and not exited.is_set() and monotonic() - start < 10
        assert row["status"] == "timeout" and row["latency_ms"] is None and "text" not in row
    finally:
        release.set()
        assert exited.wait(8)


def test_project_task_preferences_and_failover_pin(tmp_path):
    a, b = target("demo/a"), target("demo/b")
    project, alternate = tmp_path / "project", tmp_path / "other"
    settings("http://127.0.0.1:1/v1")
    model_lab.dispatch(project, "favorite", {"target": a, "enabled": True})
    model_lab.dispatch(project, "favorite", {"target": a, "task": "review", "enabled": True})
    result = model_lab.dispatch(project, "favorite", {"target": a, "enabled": False})
    assert result["favorites"] == [{**a, "task": "review"}]
    model_lab.dispatch(project, "profile", {"primary": a})
    with pytest.raises(WorkbenchError, match="Explicitly enable"):
        model_lab.dispatch(project, "profile", {"task": "review", "primary": a, "fallback": b})
    model_lab.dispatch(project, "profile", {"task": "review", "primary": a, "fallback": b, "allow_failover": True})
    assert model_lab.overview(alternate)["favorites"] == []
    assert model_lab.initial_selection(alternate, new_session=True) is None
    assert model_lab.initial_selection(project, "review", new_session=False, primary_available=lambda _: False) is None
    direct = model_lab.initial_selection(project, "other", new_session=True)
    assert direct["target"] == a and not direct["used_fallback"] and direct["task"] == ""
    unknown = model_lab.initial_selection(project, "review", new_session=True, primary_available=lambda _: None)
    assert unknown["target"] == a
    failover = model_lab.initial_selection(project, "review", new_session=True, primary_available=lambda _: False)
    assert failover["target"] == b and failover["used_fallback"]
    assert session.read_settings()["model"] == "demo/a" and "connections" not in session.read_settings()
    settings("http://127.0.0.1:2/v1")
    with pytest.raises(WorkbenchError, match="connection changed"):
        model_lab.initial_selection(project, "review", new_session=True, primary_available=lambda _: False)


def test_profiles_preserve_workdir_and_reject_different_accounts(tmp_path):
    base = "http://127.0.0.1:1/v1"
    settings(base, gateway={"api_base": base, "accounts": {"alpha-": "one", "beta-": "two"}})
    project, workdir = tmp_path / "project", tmp_path / "workdir"
    with pytest.raises(WorkbenchError, match="same connection, endpoint and account"):
        model_lab.dispatch(project, "profile", {"primary": target("alpha-a"), "fallback": target("beta-b"),
                                                 "allow_failover": True})
    model_lab.dispatch(project, "profile", {"primary": target("alpha-a"), "fallback": target("alpha-b"),
                                             "allow_failover": True})
    choice = model_lab.initial_selection(project, new_session=True, primary_available=lambda _: False)
    cfg = session.new_config(workdir, interactive=True, overrides=model_lab.session_overrides(choice))
    assert cfg["model"] == "alpha-b" and cfg["connection_id"] == "current"
    assert cfg["api_base"] == base and cfg["accounts"]["alpha-"] == "one"
    assert cfg["workdir"] == str(workdir)


def test_only_specific_recent_probe_denial_enables_default_failover(tmp_path):
    error = {"code": "other_failure"}

    def answer(*_):
        return 404, {"error": error}, {}

    with loopback(answer) as (base, seen):
        settings(base)
        a, b = target("demo/a"), target("demo/b")
        model_lab.dispatch(tmp_path, "profile", {"primary": a, "fallback": b, "allow_failover": True})
        model_lab.dispatch(tmp_path, "probe", {"target": a, "confirm": True})
        assert not model_lab.initial_selection(tmp_path, new_session=True)["used_fallback"]
        error["code"] = "model_not_found"
        model_lab.dispatch(tmp_path, "probe", {"target": a, "confirm": True})
        assert model_lab.initial_selection(tmp_path, new_session=True)["target"] == b
        assert len(seen) == 2  # selection made no model request of its own


def test_model_usage_fork_dedup_and_context(tmp_path):
    def journal(name, project, rows):
        root = auth.home() / "sessions" / name
        (root / "log").mkdir(parents=True)
        (root / "session.json").write_text(json.dumps({"project": str(project), "cwd": str(project / "branch")}))
        file = root / "log" / "journal.jsonl"
        file.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        return file

    project = tmp_path / "project"
    first = {"kind": "model_call", "request_model": "lookup", "model": "served", "input_tokens": 50, "output_tokens": 3}
    second = {"kind": "model_call", "request_model": "other", "context_tokens": 0, "input_tokens": 0,
              "output_tokens": 4, "context_window": 32000, "connection_id": "current"}
    compact = {"kind": "model_call", "purpose": "compaction", "model": "compact", "input_tokens": 800}
    journal("001", project, [first])
    isolated = [{**compact, "purpose": purpose, "model": purpose} for purpose in
                ("research", "objective_goal", "objective_review")]
    current = journal("002", project, [first, second, compact, *isolated, {"kind": "user", "text": "secret fixture"}])
    journal("003", tmp_path / "other", [{**first, "input_tokens": 1000}])
    result = model_lab.dispatch(project, "usage", journal=current)
    by_model = {row["model"]: row for row in result["models"]}
    assert all(by_model[row["model"]]["input_tokens"] == 800 for row in isolated)
    assert by_model["served"]["calls"] == 1 and by_model["served"]["input_tokens"] == 50
    assert result["context"] == {"input_tokens": 0, "limit_tokens": 32000, "model": "other", "source": "provider"}
    assert "secret fixture" not in json.dumps(result)
    assert json.loads(model_lab_commands.run(project, "usage", journal=current)) == result


def test_unknown_context_is_not_replaced_by_the_configured_ceiling(tmp_path):
    journal = tmp_path / "journal.jsonl"
    journal.write_text('{"kind":"model_call","request_model":"demo/a","input_tokens":0,"context_window":50000}\n',
                       encoding="utf-8")
    result = model_lab.dispatch(tmp_path, "usage", journal=journal)
    assert result["context"] == {"input_tokens": None, "limit_tokens": 50_000,
                                 "model": "demo/a", "source": "unreported"}
