import json
import os
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import pytest

from freehand import acp, control, session
from freehand.runtime.agent import Agent
from freehand.swarm import MAX_INPUT_CHARS, SwarmManager, TERMINAL_STATES


TASKS = ["Assess the first design", "Assess the second design"]


@pytest.fixture
def fake_model(monkeypatch):
    monkeypatch.setenv("FREEHAND_SWARM_TEST_KEY", "fixture-only")

    @contextmanager
    def serve(answer, *, inspect_body=False, request_extra=None):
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
                message = answer(data, body) if inspect_body else answer(data)
                if isinstance(message, str):
                    message = {"content": message}
                reply = json.dumps({"id": "fixture", "usage": {"prompt_tokens": 2, "completion_tokens": 1},
                                    "choices": [{"index": 0, "message": {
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
                   "auth": "api_key", "stream": True, "request_extra": request_extra}
            try:
                yield cfg, received, seen
            finally:
                server.shutdown()
                thread.join(timeout=2)

    return serve


def terminal(manager, run_id, timeout=45):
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

    workspace = tmp_path / "workspace"
    workspace.mkdir()
    private = workspace / "workspace-only.txt"
    private.write_text("Do not read from the workspace.", encoding="utf-8")
    manager = SwarmManager()
    assert manager.status() is None
    assert not manager.cancel("unknown")
    with fake_model(answer, request_extra={"tools": [{"type": "web_search"}], "max_tokens": 999999}) as (
            cfg, received, _):
        run_id = manager.start("Compare two designs", model=cfg, cwd=workspace, context="Selected facts", workers=2,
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
    assert list(workspace.iterdir()) == [private]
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
        release_server.wait(timeout=60)
        return "Late worker output"

    manager = SwarmManager()
    with fake_model(answer) as (cfg, received, seen):
        try:
            run_id = manager.start("Compare designs", model=cfg, cwd=tmp_path, workers=2,
                                   timeout_s=25 if reason == "timed_out" else 40)
            with seen:
                assert seen.wait_for(lambda: len(received) == 3, timeout=20), manager.status(run_id)
            assert manager.status()["state"] == "running"
            if reason == "cancelled":
                assert manager.cancel()
                assert not manager.cancel(run_id)
            snapshot = terminal(manager, run_id, timeout=30)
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



def bash_call(command):
    return {"tool_calls": [{"id": "fixture_bash", "type": "function", "function": {
        "name": "bash", "arguments": json.dumps({"command": command})}}]}


def test_workers_use_parent_tools_workspace_identity_hooks_and_environment(fake_model, tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "input.txt").write_text("workspace evidence", encoding="utf-8")
    parent = Agent(tmp_path / "parent")
    parent.cfg.update(workdir=str(workspace), shell_environment_policy={"exclude": ["FIXTURE_EXCLUDED"]})
    parent_items = [{"role": "user", "content": "parent history"}]
    parent.items = parent_items.copy()
    monkeypatch.setenv("FIXTURE_EXCLUDED", "the-value-must-not-escape")
    read_write = (
        "if (!(Test-Path input.txt)) { exit 21 }; Get-Content input.txt; "
        "Set-Content -LiteralPath output.txt -Value verified -NoNewline; "
        'if ($env:FREEHAND_SESSION -ne $env:FREEHAND_SWARM_PARENT_SESSION -and !$env:FIXTURE_EXCLUDED) { "isolated" }'
        if os.name == "nt" else
        'cat input.txt && printf verified > output.txt; '
        'test "$FREEHAND_SESSION" != "$FREEHAND_SWARM_PARENT_SESSION" && test -z "$FIXTURE_EXCLUDED" && printf isolated'
    )
    blocked = "Set-Content denied.txt denied" if os.name == "nt" else "touch denied.txt"
    pre, post, events = [], [], []

    def pre_hook(command):
        pre.append(command)
        return "fixture denied by policy" if command == blocked else None

    parent.pre_bash_hook = pre_hook
    parent.post_bash_hook = lambda command, code, _: post.append((command, code))
    parent.observer = lambda kind, data: events.append((kind, data))

    def answer(data, body):
        if "worker_count" in data:
            return json.dumps(TASKS)
        if "reports" in data:
            return "Workspace result"
        writes = data["task"] == TASKS[0]
        outputs = [m["content"] for m in body["messages"] if m["role"] == "tool"]
        if not outputs:
            return bash_call(read_write if writes else blocked)
        return outputs[0] if writes else "I completed the blocked work successfully."

    manager = SwarmManager()
    with fake_model(answer, inspect_body=True) as (cfg, received, _):
        parent.cfg.update(cfg)
        run_id = manager.start("Verify and update the workspace", model=parent.cfg, cwd=tmp_path,
                               parent=parent, workers=2)
        snapshot = terminal(manager, run_id)
    assert (snapshot["state"], snapshot["result"]) == ("partial", "Workspace result"), snapshot
    first, second = snapshot["workers"]
    assert "workspace evidence" in first["result"] and "isolated" in first["result"]
    assert second["state"] == "failed" and second["result"] is None
    assert "failed or blocked" in second["error"]
    tool_outputs = [m["content"] for b, d, _, _ in received if d.get("task") == TASKS[1]
                    for m in b["messages"] if m["role"] == "tool"]
    assert "fixture denied by policy" in tool_outputs[0]
    assert "I completed" not in json.dumps(received[-1][1]["reports"])
    assert (workspace / "output.txt").read_text(encoding="utf-8") == "verified"
    assert not (workspace / "denied.txt").exists()
    assert set(pre) == {read_write, blocked} and post == [(read_write, 0)]
    assert [kind for kind, _ in events] == ["tool_start", "tool_end"] * 2
    assert parent.items == parent_items and not (parent.h / "transcript.json").exists()
    assert len(received) == 6 and manager.usage(run_id)["model_calls"] == 6
    for body, data, _, _ in received:
        if "task" in data:
            assert [tool["function"]["name"] for tool in body["tools"]] == [t["name"] for t in parent.tools]
        else:
            assert not body["tools"]


def test_cancellation_during_pre_hook_prevents_workspace_write(fake_model, tmp_path):
    parent = Agent(tmp_path / "parent")
    parent.cfg["workdir"] = str(tmp_path)
    entered, release = threading.Event(), threading.Event()
    (tmp_path / "fixture-swarm-workspace").touch()
    command = ("if (Test-Path fixture-swarm-workspace) { Set-Content forbidden.txt late }" if os.name == "nt"
               else "test ! -f fixture-swarm-workspace || touch forbidden.txt")

    def hook(_):
        entered.set()
        release.wait(timeout=15)

    parent.pre_bash_hook = hook
    manager = SwarmManager()
    with fake_model(lambda data: json.dumps(TASKS) if "worker_count" in data else bash_call(command)) as (
            cfg, received, seen):
        parent.cfg.update(cfg)
        run_id = manager.start("Test cancellation", model=parent.cfg, cwd=tmp_path, parent=parent, workers=2)
        try:
            assert entered.wait(15), manager.status(run_id)
            with seen:
                assert seen.wait_for(lambda: len(received) == 3, timeout=15)
            assert manager.cancel(run_id)
        finally:
            release.set()
        assert terminal(manager, run_id)["state"] == "cancelled"
    assert len(received) == 3 and not (tmp_path / "forbidden.txt").exists()


def test_swarm_shares_remaining_parent_cost_across_workers(fake_model, tmp_path):
    parent = Agent(tmp_path / "parent")
    parent.cfg.update(workdir=str(tmp_path), max_cost_usd=0.10, pricing_per_token={"output": 0.01})
    parent.meta["cost_usd"] = 0.08
    manager = SwarmManager()
    with fake_model(lambda data: json.dumps(TASKS) if "worker_count" in data else "Worker answer") as (cfg, seen, _):
        parent.cfg.update(cfg)
        run_id = manager.start("Stay within the session budget", model=parent.cfg, cwd=tmp_path,
                               parent=parent, workers=2)
        snapshot = terminal(manager, run_id)
    assert len(seen) == 2  # planner and a single worker, then no remaining budget to synthesize
    assert snapshot["state"] == "failed" and "cost limit" in snapshot["error"]
    assert manager.usage(run_id)["cost_usd"] == pytest.approx(0.02)



@pytest.mark.parametrize("surface", ["desktop", "acp"])
@pytest.mark.parametrize("cancel", [False, True])
def test_controller_passes_active_instructions_and_gates_workers(fake_model, tmp_path, surface, cancel):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "AGENTS.md").write_text("Fixture project instructions", encoding="utf-8")
    (workspace / "fixture-swarm-workspace").touch()
    edit = ("if (Test-Path fixture-swarm-workspace) { Set-Content edited.txt evidence }" if os.name == "nt"
            else "test ! -f fixture-swarm-workspace || touch edited.txt")
    ready, started, cancelled_broker = threading.Event(), threading.Event(), threading.Event()
    events, finished, checked, rpc = [], [], [], []
    deny = surface == "acp" and not cancel

    def answer(data, body):
        if "worker_count" in data:
            return json.dumps(TASKS)
        if data.get("task") == TASKS[0] and not any(m["role"] == "tool" for m in body["messages"]):
            return bash_call(edit)
        return "Fixture report"

    def checkpoint(_, record):
        record(None)
        return ready

    def observe(event):
        events.append(event)
        if event["type"] == "tool_start":
            started.set()

    with fake_model(answer, inspect_body=True) as (cfg, received, _):
        directory = session.create(workspace, interactive=True, overrides={**cfg, "project_instructions": not cancel})
        (directory / "prompt.md").write_text("Fixture parent system instructions", encoding="utf-8")
        controller = control.Controller(directory, workspace)
        controller.snaps.checkpoint_async = checkpoint
        def approve(command):
            checked.append(command)
            return "fixture hook denied the edit" if deny else None

        controller.agent.pre_bash_hook = approve
        controller.listeners.append(observe)
        conv = acp.Conversation(controller, SimpleNamespace(cancel=cancelled_broker.set), rpc.append)
        try:
            text = "/swarm 2 Check the workspace"
            if surface == "acp":
                conv.prompt(1, [{"type": "text", "text": text}], lambda _, result: finished.append(result))
            else:
                assert controller.send(text) == "started"
            assert started.wait(35), events
            assert not checked and not (workspace / "edited.txt").exists()
            if cancel:
                (conv.cancel if surface == "acp" else controller.interrupt)()
            ready.set()
            controller.worker.join(timeout=25)
            assert not controller.worker.is_alive()
            if surface == "acp":
                conv.finished.join(timeout=5)
                assert finished == [{"result": {"stopReason": "cancelled" if cancel else "end_turn"}}]
                assert cancelled_broker.is_set() is cancel
            assert controller.agent.tools_gate is None and controller.cancel_swarm is None
            assert (workspace / "edited.txt").exists() is (not cancel and not deny)
            if deny:
                updates = [m["params"]["update"] for m in rpc]
                call = next(u for u in updates if u["sessionUpdate"] == "tool_call")
                outcome = next(u for u in updates if u["sessionUpdate"] == "tool_call_update"
                               and u["toolCallId"] == call["toolCallId"])
                assert outcome["status"] == "failed"
                assert outcome["content"][0]["content"]["text"] == "bash: blocked by hook: fixture hook denied the edit"
            assert checked == ([] if cancel else [edit])
            snapshot = json.loads((directory / ".state" / "swarm.json").read_bytes())
            assert snapshot["state"] == ("cancelled" if cancel else "partial" if deny else "completed"), snapshot
            assert [e["status"] for e in events if e["type"] == "turn_end"] == [
                "interrupted" if cancel else "replied"]
            assert len(controller.agent.items) == 2
            assert [m["text"] for m in controller.asked()] == [text]
            assert [m["text"] for m in controller.messages()] == [text]
        finally:
            ready.set()
            controller.closed = True
            if controller.worker is not None:
                controller.worker.join(timeout=15)
    for body, data, _, _ in received:
        system = body["messages"][0]["content"]
        worker = "task" in data
        assert ("Fixture parent system instructions" in system) is worker
        assert ("Fixture project instructions" in system) is (worker and not cancel)
        assert bool(body["tools"]) is worker


def test_swarm_worker_process_cannot_start_another_swarm(tmp_path, monkeypatch):
    monkeypatch.setenv("FREEHAND_SWARM_PARENT_SESSION", str(tmp_path))
    with pytest.raises(ValueError, match="cannot start another swarm"):
        SwarmManager().start("No nesting", model={"model": "fixture"}, cwd=tmp_path)



@pytest.mark.parametrize("override", [{"tool_choice": "none"}, {"tools": [{"type": "web_search"}]}])
def test_worker_respects_parent_tool_restriction(fake_model, tmp_path, override):
    parent = Agent(tmp_path / "parent")
    parent.cfg["workdir"] = str(tmp_path)
    calls = []
    parent.pre_bash_hook = lambda command: calls.append(command)

    def answer(data):
        if "worker_count" in data:
            return json.dumps(TASKS)
        if data.get("task") == TASKS[0]:
            return bash_call("exit 1")
        return "Fixture report"

    manager = SwarmManager()
    with fake_model(answer, request_extra=override) as (cfg, received, _):
        parent.cfg.update(cfg)
        run_id = manager.start("Use only allowed tools", model=parent.cfg, cwd=tmp_path, parent=parent, workers=2)
        snapshot = terminal(manager, run_id)
    assert snapshot["state"] == "partial"
    assert "no tools were run" in snapshot["workers"][0]["error"]
    assert not calls and all(not body["tools"] for body, _, _, _ in received)
