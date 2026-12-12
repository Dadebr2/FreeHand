import json
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from freehand.swarm import MAX_INPUT_CHARS, SwarmManager, TERMINAL_STATES


TASKS = ["Assess the first design", "Assess the second design"]


@pytest.fixture
def fake_model(monkeypatch):
    monkeypatch.setenv("FREEHAND_SWARM_TEST_KEY", "fixture-only")

    @contextmanager
    def serve(answer):
        received = []
        seen = threading.Condition()

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                data = json.loads(body["messages"][1]["content"])
                with seen:
                    received.append((body, data, self.path, self.headers.get("Authorization")))
                    seen.notify_all()
                message = answer(data)
                if isinstance(message, str):
                    message = {"content": message}
                reply = json.dumps({"id": "fixture", "choices": [{"index": 0, "message": {
                    "role": "assistant", **message}, "finish_reason": "stop"}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(reply)))
                try:
                    self.end_headers()
                    self.wfile.write(reply)
                except (ConnectionError, OSError):
                    pass  # the real transport closes the connection on cancellation

        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
            thread.start()
            cfg = {"provider": "openai-chat", "model": "qwen4-fixture", "reasoning_effort": "low",
                   "api_base": f"http://127.0.0.1:{server.server_port}/v1", "api_key_env": "FREEHAND_SWARM_TEST_KEY",
                   "auth": "api_key", "stream": True,
                   "request_extra": {"tools": [{"type": "web_search"}], "max_tokens": 999999}}
            try:
                yield cfg, received, seen
            finally:
                server.shutdown()
                thread.join(timeout=2)

    return serve


def terminal(manager, run_id, timeout=20):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        snapshot = manager.status(run_id)
        if snapshot["state"] in TERMINAL_STATES:
            return snapshot
        time.sleep(0.01)
    pytest.fail(f"Swarm did not finish: {manager.status(run_id)}")


def test_swarm_partitions_overlapping_requests_and_synthesizes_independent_contexts(fake_model, tmp_path):
    both_workers = threading.Barrier(3)

    def answer(data):
        if "worker_count" in data:
            return json.dumps(TASKS)
        if "task" in data:
            both_workers.wait(timeout=15)
            return "Report: " + data["task"]
        return "Combined comparison."

    private = tmp_path / "workspace-only.txt"
    private.write_text("Do not read from the workspace.", encoding="utf-8")
    manager = SwarmManager()
    assert manager.status() is None
    assert not manager.cancel("unknown")
    with fake_model(answer) as (cfg, received, _):
        run_id = manager.start("Compare two designs", model=cfg, cwd=tmp_path, context="Selected facts", workers=2,
                               timeout_s=30)
        cfg["model"] = "changed-after-start"
        with pytest.raises(RuntimeError, match="already running"):
            manager.start("Another run", model=cfg, cwd=tmp_path)
        try:
            both_workers.wait(timeout=15)
        except threading.BrokenBarrierError:
            manager.cancel(run_id)
            pytest.fail(f"Workers did not overlap: {manager.status(run_id)}, {len(received)} requests")
        snapshot = terminal(manager, run_id)
        assert snapshot["state"] == "completed"
        assert snapshot["result"] == "Combined comparison."
        assert [w["task"] for w in snapshot["workers"]] == TASKS
        assert [w["result"] for w in snapshot["workers"]] == ["Report: " + task for task in TASKS]
        snapshot["workers"][0]["result"] = "does not mutate manager state"
        assert manager.status()["workers"][0]["result"] == "Report: " + TASKS[0]
        assert not manager.cancel(run_id)
    assert len(received) == 4
    goal = {"goal": "Compare two designs", "context": "Selected facts"}
    assert received[0][1] == {**goal, "worker_count": 2}
    assert all(data == {**goal, "task": data["task"]} for _, data, _, _ in received[1:3])
    assert [entry["result"] for entry in received[3][1]["reports"]] == ["Report: " + task for task in TASKS]
    for body, data, path, auth in received:
        assert body["model"] == "qwen4-fixture" and body["reasoning_effort"] == "low"
        assert body["tools"] == [] and 0 < body["max_tokens"] <= 4096
        assert body["stream"] and "stream_options" not in body
        assert len(body["messages"]) == 2 and data["context"] == "Selected facts"
        assert path == "/v1/chat/completions" and auth == "Bearer fixture-only"
    assert list(tmp_path.iterdir()) == [private]
    assert private.read_text(encoding="utf-8") == "Do not read from the workspace."


def test_declines_even_unsolicited_tool_calls_and_synthesizes_partial_results(fake_model, tmp_path):
    target = tmp_path / "must-not-write"

    def answer(data):
        if "worker_count" in data:
            return json.dumps(TASKS)
        if data.get("task") == TASKS[0]:
            return {"tool_calls": [{"id": "fixture_call", "type": "function", "function": {
                "name": "bash", "arguments": json.dumps({"cmd": f'echo fixture > "{target}"'})}}]}
        return "Surviving report" if "task" in data else "Partial answer"

    manager = SwarmManager()
    with fake_model(answer) as (cfg, received, _):
        snapshot = terminal(manager, manager.start("Compare designs", model=cfg, cwd=tmp_path, workers=2))
    assert snapshot["state"] == "partial" and snapshot["result"] == "Partial answer"
    assert [w["state"] for w in snapshot["workers"]] == ["failed", "completed"]
    assert "no tools were run" in snapshot["workers"][0]["error"]
    assert received[-1][1]["reports"][0]["state"] == "failed"
    assert received[-1][1]["reports"][1]["result"] == "Surviving report"
    assert not target.exists()


@pytest.mark.parametrize("reason", ["cancelled", "timed_out"])
def test_stops_inflight_native_requests_before_synthesis(fake_model, tmp_path, reason):
    release_server = threading.Event()

    def answer(data):
        if "worker_count" in data:
            return json.dumps(TASKS)
        release_server.wait(timeout=20)
        return "Late worker output"

    manager = SwarmManager()
    with fake_model(answer) as (cfg, received, seen):
        try:
            run_id = manager.start("Compare designs", model=cfg, cwd=tmp_path, workers=2,
                                   timeout_s=8 if reason == "timed_out" else 25)
            with seen:
                assert seen.wait_for(lambda: len(received) == 3, timeout=7), manager.status(run_id)
            assert manager.status()["state"] == "running"
            if reason == "cancelled":
                assert manager.cancel()
                assert not manager.cancel(run_id)
            snapshot = terminal(manager, run_id, timeout=10)
            assert snapshot["state"] == reason and snapshot["result"] is None
            assert [w["state"] for w in snapshot["workers"]] == [reason, reason]
            assert len(received) == 3
        finally:
            release_server.set()


def test_invalid_plan_stops_before_dispatch(fake_model, tmp_path):
    manager = SwarmManager()
    with fake_model(lambda _: json.dumps(["Same", " same "])) as (cfg, received, _):
        snapshot = terminal(manager, manager.start("Compare", model=cfg, cwd=tmp_path, workers=2))
    assert snapshot["state"] == "failed" and "distinct tasks" in snapshot["error"]
    assert snapshot["workers"] == [] and len(received) == 1


@pytest.mark.parametrize("options", [{"workers": 5}, {"timeout_s": float("nan")}, {"context": "x" * MAX_INPUT_CHARS}])
def test_rejects_unbounded_starts(tmp_path, options):
    manager = SwarmManager()
    with pytest.raises(ValueError):
        manager.start("Compare", model={"model": "fixture"}, cwd=tmp_path, **options)
    assert manager.status() is None
