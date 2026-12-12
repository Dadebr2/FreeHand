import json
import os
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
import threading
import time

import pytest

from freehand import swarm, swarm_worktrees


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("FREEHAND_HOME", str(tmp_path / "freehand-home"))
    monkeypatch.delenv("FREEHAND_AUTH_BASE", raising=False)
    monkeypatch.delenv("FREEHAND_SWARM_PARENT_SESSION", raising=False)


@pytest.fixture
def offline_model(monkeypatch):
    monkeypatch.setenv("FREEHAND_SWARM2_FIXTURE_KEY", "test-only")

    @contextmanager
    def serve(answer, *, inspect_body=False):
        received = []
        changed = threading.Condition()

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                data = json.loads(body["messages"][1]["content"])
                with changed:
                    received.append((body, data))
                message = answer(data, body) if inspect_body else answer(data)
                if isinstance(message, str):
                    message = {"content": message}
                payload = json.dumps({"id": "offline", "usage": {"prompt_tokens": 2, "completion_tokens": 1},
                                      "choices": [{"index": 0, "finish_reason": "stop",
                                                   "message": {"role": "assistant", **message}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                try:
                    self.end_headers()
                    self.wfile.write(payload)
                except OSError:
                    pass  # Expected when the supervisor aborts a request.

        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
            thread.start()
            config = {"provider": "openai-chat", "model": "qwen4-fixture", "reasoning_effort": "low",
                      "api_base": f"http://127.0.0.1:{server.server_port}/v1", "auth": "api_key", "stream": False,
                      "api_key_env": "FREEHAND_SWARM2_FIXTURE_KEY"}
            try:
                yield config, received, changed
            finally:
                server.shutdown()
                thread.join(timeout=2)

    return serve


MODEL = {"model": "fixture", "provider": "openai-chat"}
ROLE = "worker-1"


def wait_for(owner, job, predicate, timeout=120):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        status = owner.status(job)
        if predicate(status):
            return status
        time.sleep(0.01)
    describe = [(w["id"], w["state"], w["error"]) for w in status["workers"]]
    pytest.fail(f"Swarm stayed in {status['state']}: {describe}; storage: {status['storage_error']}")


def done(owner, job):
    return wait_for(owner, job, lambda s: s["state"] in swarm.TERMINAL_STATES)


def test_saved_roles_select_model_effort_skills_and_independent_review(offline_model, tmp_path):
    team = {"roles": [{"id": "analysis", "instructions": "Check citations", "skills": ["citations"],
                       "model": "worker-alias", "effort": "high"}, {"id": "timeline"}],
            "reviewer": {"model": "review-alias", "effort": "medium"}}

    def respond(data):
        if "worker_count" in data:
            return json.dumps(["Bound the claims", "Build the evidence timeline"])
        if "worker_id" in data:
            return "Worker report for " + data["worker_id"]
        return "Combined" if "review" in data else "Independent gaps"

    with offline_model(respond) as (cfg, seen, _), swarm.SwarmSupervisor(tmp_path / "jobs") as owner:
        cfg.update(stream=False, pricing_per_token={"output": 0.01})
        owner.save_profile("schema", team)
        for bad in ({"roles": [{"id": "../escape"}]}, {"roles": [{"id": "worker", "api_base": "override"}]}):
            with pytest.raises(ValueError):
                owner.save_profile("invalid", bad)
        opened = []

        def resolve_skill(name):
            opened.append(name)
            return "Fixture skill instructions"

        job = owner.start("Compare", model=cfg, cwd=tmp_path, profile="schema", resolve_skill=resolve_skill,
                          resolve_model=lambda name: cfg | {"model": name, "catalog_efforts": ["medium", "high"]})
        state = done(owner, job)
    assert opened == ["citations"]
    assert state["state"] == "completed" and state["result"] == "Combined"
    assert state["review"]["result"] == "Independent gaps"
    assert state["usage"]["model_calls"] == 5 and state["usage"]["cost_usd"] == pytest.approx(0.05)
    assert state["workers"][0]["stats"]["input_tokens"] == 2
    body, data, *_ = next(entry for entry in seen if entry[1].get("worker_id") == "analysis")
    assert (body["model"], body["reasoning_effort"]) == ("worker-alias", "high")
    assert data["selected_skills"] == {"citations": "Fixture skill instructions"}
    assert data["role_instructions"] == "Check citations"
    assert seen[-2][0]["model"] == "review-alias" and seen[-2][0]["reasoning_effort"] == "medium"
    assert seen[-1][1]["review"]["result"] == "Independent gaps"
    assert all(not body["tools"] for body, *_ in seen)
    saved = (tmp_path / "jobs" / f"job-{job}.json").read_text(encoding="utf-8")
    assert all(needle not in saved for needle in (cfg["api_base"], cfg["api_key_env"], "Fixture skill instructions"))
    with swarm.SwarmSupervisor(tmp_path / "jobs") as owner:
        assert owner.list_profiles()["schema"]["roles"][0]["model"] == "worker-alias"
        assert owner.list_jobs()[0]["state"] == "completed"


def test_worker_redirect_message_and_cancel_do_not_publish_stale_output(offline_model, tmp_path):
    release = threading.Event()
    initial = threading.Barrier(3)

    def respond(data, body):
        if data.get("task") in ("Old assignment", "Cancelled assignment"):
            initial.wait(timeout=90)
            release.wait(timeout=120)
            return "Stale answer"
        if data.get("task") == "New assignment":
            notes = json.loads(body["messages"][-1]["content"])["operator_messages"]
            return notes[0]["text"]
        return "Partial synthesis"

    team = {"roles": [{"id": "first"}, {"id": "second"}]}
    with offline_model(respond, inspect_body=True) as (cfg, _, _), swarm.SwarmSupervisor(tmp_path / "state") as owner:
        job = owner.start("Test controls", model=cfg | {"stream": False}, cwd=tmp_path, profile=team,
                          tasks={"first": "Old assignment", "second": "Cancelled assignment"})
        try:
            initial.wait(90)
            note = owner.message(job, "New evidence", worker_id="first")
            assert owner.redirect(job, "first", "New assignment")
            assert owner.cancel(job, "second")
        finally:
            release.set()
        state = done(owner, job)
    assert state["state"] == "partial"
    assert [w["state"] for w in state["workers"]] == ["completed", "cancelled"]
    assert state["workers"][0]["result"] == "New evidence"
    assert state["workers"][0]["delivered_message_id"] == note
    assert state["workers"][0]["stats"]["attempts"] == 2
    assert state["workers"][1]["result"] is None


def test_message_arriving_in_request_gets_a_tool_free_follow_up(offline_model, tmp_path):
    started, release = threading.Event(), threading.Event()

    def respond(data, body):
        if "previous_report" in data:
            assert not body["tools"]
            return json.loads(body["messages"][-1]["content"])["operator_messages"][0]["text"]
        if "task" in data:
            started.set()
            release.wait(120)
            return "Initial report"
        return data["reports"][0]["result"]

    with offline_model(respond, inspect_body=True) as (cfg, _, _), swarm.SwarmSupervisor(tmp_path / "state") as owner:
        job = owner.start("Discuss", model=cfg | {"stream": False}, cwd=tmp_path, workers=1, tasks={ROLE: "Draft"})
        try:
            assert started.wait(90)
            owner.message(job, "Revised evidence")
        finally:
            release.set()
        final = done(owner, job)
    assert final["result"] == "Revised evidence"
    assert final["workers"][0]["stats"]["model_calls"] == 2


def test_crash_resume_keeps_completed_workers_and_requires_rebinding(offline_model, tmp_path):
    release = threading.Event()

    def respond(data):
        if data.get("task") == "Interrupted" and not release.is_set():
            release.wait(timeout=120)
        return "Resumed report"

    # The child exits after both durable checkpoints, without close(), to exercise the process lock and recovery.
    child = '''import json, os, sys, time
from freehand.swarm import SwarmSupervisor
state, cwd, model_json = sys.argv[1:]
owner = SwarmSupervisor(state)
job = owner.start("Recover", model=json.loads(model_json), cwd=cwd, workers=2,
                  tasks={"worker-1": "Complete", "worker-2": "Interrupted"})
for _ in range(12000):
    first, second = owner.status(job)["workers"]
    if first["state"] == "completed" and second["in_request"]:
        print(job, flush=True)
        os._exit(0)
    time.sleep(.01)
sys.exit(2)
'''
    root = tmp_path / "jobs"
    flags = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    with offline_model(respond) as (cfg, seen, _):
        model = cfg | {"stream": False}
        paths = [str(Path(swarm.__file__).parents[1]), os.environ.get("PYTHONPATH", "")]
        env = os.environ | {"PYTHONPATH": os.pathsep.join(filter(None, paths))}
        try:
            proc = subprocess.run([sys.executable, "-c", child, str(root), str(tmp_path), json.dumps(model)],
                                  env=env, check=True, timeout=150, capture_output=True, text=True, **flags)
        finally:
            release.set()
        job = proc.stdout.strip()
        with swarm.SwarmSupervisor(root) as owner:
            assert owner.status(job)["state"] == "interrupted"
        checkpoint = root / f"job-{job}.json"
        original = checkpoint.read_bytes()
        with swarm.SwarmSupervisor(root) as owner:
            # Polling an already recovered job must preserve its last-change timestamp.
            assert checkpoint.read_bytes() == original
            with pytest.raises(RuntimeError, match="locked"):
                swarm.SwarmSupervisor(root)
            status = owner.status(job)
            assert status["state"] == "interrupted"
            assert [w["state"] for w in status["workers"]] == ["completed", "interrupted"]
            assert not status["workers"][1]["stats"]["usage_complete"]
            with pytest.raises(ValueError, match="trusted model"):
                owner.resume(job)
            with pytest.raises(ValueError, match="original model"):
                owner.resume(job, model=model | {"model": "different"})
            assert owner.resume(job, model=model)
            assert done(owner, job)["state"] == "completed"
    assert [entry[1].get("task") for entry in seen].count("Complete") == 1


def test_cost_limit_applies_across_workers_and_synthesis(offline_model, tmp_path):
    with offline_model(lambda _: "Limited") as (cfg, seen, _), swarm.SwarmSupervisor(tmp_path / "state") as owner:
        job = owner.start("Budget", model=cfg | {"stream": False, "pricing_per_token": {"output": 0.01}},
                          cwd=tmp_path, workers=2, tasks={ROLE: "First", "worker-2": "Second"}, max_cost_usd=0.01)
        final = done(owner, job)
    assert len(seen) == 1
    assert final["state"] == "partial" and "cost limit" in final["error"]
    assert final["usage"]["cost_usd"] == pytest.approx(0.01)


def test_detached_worktree_refuses_existing_unregistered_directory(monkeypatch, tmp_path):
    root, common, target = [tmp_path / name for name in ("repo", "common", "worker")]
    for path in (root, common, target):
        path.mkdir()
    sentinel = target / "uncommitted.txt"
    sentinel.write_text("keep this", encoding="utf-8")
    calls = []

    def git(_, *args, **kwargs):
        calls.append(args)
        return {"--show-toplevel": str(root), "--git-common-dir": str(common),
                "-z": f"worktree {root}\0\0"}[args[-1]]

    monkeypatch.setattr(swarm_worktrees, "_git", git)
    source = {"root": str(root), "common": str(common), "revision": "a" * 40, "relative": "."}
    with pytest.raises(RuntimeError, match="kept intact"):
        swarm_worktrees.checkout(source, target)
    assert sentinel.read_text(encoding="utf-8") == "keep this"
    assert all("add" not in args and "remove" not in args for args in calls)


def test_shell_opt_in_is_restricted_and_pause_requires_workspace_ack(offline_model, tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    parent = swarm.Agent(tmp_path / "parent")
    parent.cfg.update(workdir=str(workspace), provider="openai-chat")
    parent.tools_gate = threading.Event()
    parent.tools_gate.set()
    after_command, release = threading.Event(), threading.Event()
    authorized = []
    command = ('Set-Content -LiteralPath fixture.txt -Value fixture -NoNewline' if os.name == 'nt' else
               'printf fixture > fixture.txt')

    def policy(role, cwd, proposed):
        authorized.append((role, cwd, proposed))
        return None if (role, cwd, proposed) == (ROLE, workspace.resolve(), command) else "unexpected command"

    def respond(data, body):
        if data.get("task") == "Write":
            if not any(item["role"] == "tool" for item in body["messages"]):
                return {"tool_calls": [{"id": "fixture", "type": "function", "function": {
                    "name": "bash", "arguments": json.dumps({"command": command})}}]}
            after_command.set()
            release.wait(120)
        return "Fixture report"

    with offline_model(respond, inspect_body=True) as (cfg, _, _), swarm.SwarmSupervisor(tmp_path / "state") as owner:
        cfg.update(stream=False)
        opts = {"model": cfg, "cwd": workspace, "workers": 1, "tasks": {ROLE: "Write"}, "allow_shell": True}
        with pytest.raises(ValueError, match="checkpoint gate"):
            owner.start("Write a fixture", **opts)
        parent.cfg["request_extra"] = {"tool_choice": "none"}
        with pytest.raises(ValueError, match="parent policy"):
            owner.start("Write a fixture", **(opts | {"model": MODEL | {"provider": swarm.providers.RESPONSES}}),
                        parent=parent, authorize=policy)
        del parent.cfg["request_extra"]
        try:
            job = owner.start("Write a fixture", **opts, parent=parent, authorize=policy)
            assert after_command.wait(90), owner.status(job)["workers"][0]["error"]
            assert owner.pause(job)
            state = wait_for(owner, job, lambda s: s["state"] == "paused")
            assert state["workers"][0]["needs_ack"]
            with pytest.raises(ValueError, match="explicitly acknowledge"):
                owner.resume(job)
            assert owner.redirect(job, ROLE, "Summarize existing evidence")
            assert owner.resume(job, acknowledge_workspace=True)
            assert done(owner, job)["state"] == "completed"
        finally:
            release.set()
    assert (workspace / "fixture.txt").read_text(encoding="utf-8") == "fixture"
    assert authorized == [(ROLE, workspace.resolve(), command)]


def test_checkpoint_failure_stops_before_provider_dispatch(offline_model, monkeypatch, tmp_path):
    root = tmp_path / "state"
    with offline_model(lambda _: "Fixture report") as (cfg, seen, _):
        cfg.update(stream=False)
        with swarm.SwarmSupervisor(root) as owner:
            original = owner._store.write

            def fail_before_dispatch(name, record):
                if any(worker["in_request"] for worker in record["workers"]):
                    raise OSError("simulated unavailable volume")
                return original(name, record)

            monkeypatch.setattr(owner._store, "write", fail_before_dispatch)
            job = owner.start("Test persistence", model=cfg, cwd=tmp_path, workers=1, tasks={ROLE: "Inspect"})
            assert wait_for(owner, job, lambda status: status["storage_error"])["state"] == "interrupted"
            assert not seen
        with swarm.SwarmSupervisor(root) as owner:
            assert owner.resume(job, model=cfg)
            assert done(owner, job)["state"] == "completed"
    assert len(seen) == 2


def test_worktree_reuses_the_pinned_checkout_and_preserves_changes(monkeypatch, tmp_path):
    root, common, target = [tmp_path.resolve() / name for name in ("source", "common", "private/role-1")]
    root.mkdir()
    common.mkdir()
    revision = "f" * 40
    calls = []

    def git(cwd, *args, **kwargs):
        calls.append(args)
        if args[0] == "config":
            return ""
        if args[:2] == ("worktree", "add"):
            assert args[2:] == ("--detach", "--", str(target), revision)
            target.mkdir()
            return ""
        if args[:2] == ("worktree", "list"):
            return f"worktree {root}\0\0worktree {target}\0detached\0\0"
        return {"--show-toplevel": str(cwd), "--git-common-dir": str(common), "HEAD^{commit}": revision}[args[-1]]

    monkeypatch.setattr(swarm_worktrees, "_git", git)
    spec = swarm_worktrees.source(root, target.parent)
    assert swarm_worktrees.checkout(spec, target) == target
    edited = target / "retained.txt"
    edited.write_text("worker changes", encoding="utf-8")
    with pytest.raises(RuntimeError, match="unconfirmed worktree"):
        swarm_worktrees.checkout(spec, target)
    assert swarm_worktrees.checkout(spec, target, reuse=True) == target
    assert edited.read_text(encoding="utf-8") == "worker changes"
    assert sum(args[:2] == ("worktree", "add") for args in calls) == 1
    assert not any(args[0] in {"reset", "clean", "stash", "merge"} for args in calls)
