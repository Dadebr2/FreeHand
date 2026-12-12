import json
from contextlib import nullcontext
from pathlib import Path
import threading
from types import SimpleNamespace

import pytest

from freehand import control, objectives, objectives_runtime as runtime
from freehand.runtime import providers
from freehand.runtime.agent import Agent


@pytest.fixture
def local(tmp_path, monkeypatch):
    root = tmp_path / "sessions"
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setattr(objectives.session, "sessions_dir", lambda: root)
    monkeypatch.setattr(objectives.session, "trust", lambda cwd: cwd == project)
    monkeypatch.setattr(runtime.session, "credentials_problem", lambda cfg: None)

    def make(name, selected=project):
        directory = root / name
        directory.mkdir(parents=True)
        info = {"id": name, "cwd": str(project), "project": str(selected) if selected else None}
        (directory / "session.json").write_text(json.dumps(info), encoding="utf-8")
        agent = Agent(directory)
        agent.cfg.update(model="writer", workdir=str(project), provider=providers.RESPONSES, project_instructions=True)
        agent.prompt = "Fixture parent policy"
        agent.tools_gate = threading.Event()
        agent.tools_gate.set()
        agent.items = [{"role": "user", "content": "Unrelated conversation"}]
        events = []
        return SimpleNamespace(dir=directory, cwd=project, agent=agent, emit=events.append, events=events,
                               stopping=False, closed=False, shell_proc=None, cancel_swarm=None,
                               background_busy=lambda: False, goal_workspace=nullcontext)

    return make


def invoke(ctl, name, args=""):
    with ctl.agent._session_lock():
        return objectives.run(ctl, name, args)


def setup_goal(ctl):
    data = {"objective": "Create a marker", "criteria": ["The marker contains expected", "The exit status is 0"]}
    invoke(ctl, "goal", "set " + json.dumps(data))


def model_reply(text=None, *, command=None, status="completed"):
    item = {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": text}]}
    if command is not None:
        item = {"type": "function_call", "name": "bash", "call_id": "fixture-call",
                "arguments": json.dumps({"command": command})}
    return {"status": status, "output": [item], "usage": {"input_tokens": 5, "output_tokens": 3, "cost_usd": 0.01}}


def goal_reply(state, report):
    return model_reply(json.dumps({"next": state, "report": report}))


def test_plan_persists_and_invalid_input_does_not_replace(local):
    ctl = local("one")
    assert not (ctl.dir / ".state" / "objectives").exists()
    assert "No plan" in invoke(ctl, "plan")
    assert not (ctl.dir / ".state" / "objectives").exists()
    invoke(ctl, "plan", 'set ["Inspect fixtures", "Validate result"]')
    invoke(ctl, "plan", "done 1")
    invoke(ctl, "plan", "add Document findings")
    assert "1. [x] Inspect fixtures" in invoke(ctl, "plan", "status")
    assert "3. [ ] Document findings" in invoke(ctl, "plan")
    with pytest.raises(ValueError, match="distinct"):
        invoke(ctl, "plan", 'set ["Duplicate", "Duplicate"]')
    assert "1. [ ] Inspect fixtures" in invoke(ctl, "plan", "reopen 1")
    assert "Inspect fixtures" not in invoke(local("two"), "plan")
    assert not (ctl.dir / "transcript.json").exists()


def test_plan_rename_preserves_the_record_except_for_the_step_text(local):
    ctl = local("rename")
    invoke(ctl, "plan", 'set ["Inspect fixture", "Report results"]')
    invoke(ctl, "plan", "done 1")
    invoke(ctl, "goal", 'set {"objective":"Check the fixture","criteria":["Has evidence"]}')
    invoke(ctl, "goal", "verify 1 Observed the expected output")
    directory = ctl.dir / ".state" / "objectives"
    path = directory / "plan.json"
    goal_before = (directory / "goal.json").read_bytes()
    record = json.loads(path.read_bytes())
    record["steps"][0]["evidence"] = ["Fixture output captured"]
    record["notes"] = "Plan notes"
    path.write_text(json.dumps(record), encoding="utf-8")

    assert "/plan rename N NEW_TEXT" in invoke(ctl, "plan", "help")
    assert invoke(ctl, "plan", 'rename 1 Inspect "quoted" output') == (
        'Plan\n1. [x] Inspect "quoted" output\n2. [ ] Report results')
    record["steps"][0]["text"] = 'Inspect "quoted" output'
    assert json.loads(path.read_bytes()) == record
    assert (directory / "goal.json").read_bytes() == goal_before
    assert '1. [x] Inspect "quoted" output' in invoke(ctl, "plan", "status")


def test_plan_rename_rejects_invalid_input_without_writing(local):
    ctl = local("invalid-rename")
    with pytest.raises(ValueError, match="entry number"):
        invoke(ctl, "plan", "rename 1 New title")
    path = ctl.dir / ".state" / "objectives" / "plan.json"
    assert not path.exists()
    invoke(ctl, "plan", 'set ["Inspect fixture", "Report results"]')
    before = path.read_bytes()
    for args in ("rename", "rename 1", "rename 0 New", "rename 3 New", "rename 1 Report results",
                 "rename 1 First line\nSecond line", "rename 1 Bad\x00text", "rename 1 " + "a" * 501):
        with pytest.raises(ValueError):
            invoke(ctl, "plan", args)
        assert path.read_bytes() == before


def test_goal_uses_runtime_hooks_and_requires_operator_evidence(local, monkeypatch):
    ctl = local("executor")
    setup_goal(ctl)
    received = []
    before, after = [], []
    ctl.agent.pre_bash_hook = lambda cmd: before.append(cmd) or ("fixture policy" if "denied" in cmd else None)
    ctl.agent.post_bash_hook = lambda cmd, rc, duration: after.append((cmd, rc))
    replies = iter([model_reply(command="echo denied > forbidden.txt"),
                    model_reply(command="echo expected > marker.txt"),
                    goal_reply("verify", "Model claims all checks passed.")])

    def call(agent):
        received.append(json.dumps(agent.items))
        return next(replies)

    monkeypatch.setattr(Agent, "call_model", call)
    result = invoke(ctl, "goal", "run 4")
    assert "Execution: awaiting operator verification" in result
    assert "Acceptance: 0/2" in result
    assert "Complete by" not in result
    assert "fixture policy" in received[1]
    assert "[exit 0" in received[2]
    assert len(before) == 2 and after == [("echo expected > marker.txt", 0)]
    assert (ctl.cwd / "marker.txt").read_text().strip() == "expected"
    assert not (ctl.cwd / "forbidden.txt").exists()
    assert all("Unrelated conversation" not in items for items in received)
    assert ctl.agent.items == [{"role": "user", "content": "Unrelated conversation"}]
    assert ctl.agent.meta["model_calls"] == 3
    assert ctl.agent.meta["cost_usd"] == 0.03
    assert ctl.agent.meta["bash_calls"] == 1
    assert not (ctl.dir / "transcript.json").exists()
    with pytest.raises(ValueError, match="Observable evidence"):
        invoke(ctl, "goal", "verify 1")
    assert "Complete by" not in invoke(ctl, "goal", "verify 1 Checked marker.txt contents: expected")
    assert "Complete by operator verification" in invoke(ctl, "goal", "verify 2 Shell receipt shows exit 0")
    assert "Complete by" not in invoke(ctl, "goal", "reopen 2")


def test_goal_bounds_iterations_and_recovers_running_record(local, monkeypatch):
    ctl = local("bounded")
    setup_goal(ctl)
    calls = []

    def call(agent):
        calls.append(agent)
        return goal_reply("continue", f"progress case {len(calls)}")

    monkeypatch.setattr(Agent, "call_model", call)
    assert "iteration budget reached" in invoke(ctl, "goal", "run 2")
    assert len(calls) == 2
    path = ctl.dir / ".state" / "objectives" / "goal.json"
    old = json.loads(path.read_text(encoding="utf-8"))
    old["execution"] = "running"
    path.write_text(json.dumps(old), encoding="utf-8")
    assert "interrupted" in invoke(ctl, "goal")
    assert len(calls) == 2
    ctl.agent.tools_gate = None
    with pytest.raises(ValueError, match="checkpoint gate"):
        invoke(ctl, "goal", "run")
    assert len(calls) == 2


def test_stop_cancels_active_goal_and_keeps_existing_evidence(local, monkeypatch):
    ctl = local("stopped")
    setup_goal(ctl)
    invoke(ctl, "goal", "verify 1 Before starting, checked existing marker")
    entered = threading.Event()

    def call(agent):
        entered.set()
        assert agent._cancel.wait(5)
        agent._check_cancel()

    monkeypatch.setattr(Agent, "call_model", call)
    replies = []
    worker = threading.Thread(target=lambda: replies.append(invoke(ctl, "goal", "run 4")), daemon=True)
    worker.start()
    assert entered.wait(5)
    ctl.stopping = True
    ctl.agent.cancel()
    ctl.cancel_swarm()
    worker.join(5)
    assert not worker.is_alive()
    assert "stopped by operator" in replies[0]
    assert "Acceptance: 1/2" in invoke(ctl, "goal")
    assert ctl.cancel_swarm is None


@pytest.mark.parametrize("trust", [False, None, True])
def test_goal_denies_untrusted_workspace_tools_even_after_checkpoint(local, monkeypatch, trust):
    ctl = local("trust")
    setup_goal(ctl)
    current = trust
    monkeypatch.setattr(runtime.session, "trust", lambda cwd: current)
    ctl.agent.pre_bash_hook = lambda cmd: pytest.fail("A blocked tool reached the shell hook")

    def release_checkpoint(timeout):
        nonlocal current
        current = False
        return True

    monkeypatch.setattr(ctl.agent.tools_gate, "wait", release_checkpoint)
    received = []

    def call(agent):
        received.append(json.dumps(agent.items))
        if len(received) == 1:
            assert bool(agent.tools) is (trust is True)
            return model_reply(command="echo unexpected > denied.txt")
        return goal_reply("blocked", "Shell access denied.")

    monkeypatch.setattr(Agent, "call_model", call)
    assert "Execution: blocked" in invoke(ctl, "goal", "run")
    assert "blocked by the parent session" in received[1]
    assert not (ctl.cwd / "denied.txt").exists()
    assert ctl.agent.meta["model_calls"] == 2 and ctl.agent.meta["bash_calls"] == 0


def test_goal_stop_at_checkpoint_accounts_for_completed_model_once(local, monkeypatch):
    ctl = local("stop-at-gate")
    setup_goal(ctl)
    parent = ctl.agent
    parent.meta.update(model_calls=3, cost_usd=0.25, last_context_tokens=120)
    parent.context_est = 140
    parent.pre_bash_hook = lambda cmd: pytest.fail("A cancelled tool reached the shell hook")
    monkeypatch.setattr(Agent, "call_model", lambda agent: model_reply(command="echo unexpected > cancelled.txt"))

    def stop_at_checkpoint(timeout):
        ctl.stopping = True
        parent.cancel()
        ctl.cancel_swarm()
        return True

    monkeypatch.setattr(parent.tools_gate, "wait", stop_at_checkpoint)
    assert "stopped by operator" in invoke(ctl, "goal", "run")
    assert ctl.cancel_swarm is None
    assert parent.meta["model_calls"] == 4 and parent.meta["cost_usd"] == 0.26
    assert parent.meta["last_context_tokens"] == 120 and parent.context_est == 140
    assert parent.items == [{"role": "user", "content": "Unrelated conversation"}]
    assert parent.meta["bash_calls"] == 0
    assert not (ctl.cwd / "cancelled.txt").exists()


def test_independent_review_selects_model_and_never_executes_tools(local, monkeypatch):
    ctl = local("review")
    ctl.agent.cfg["request_extra"] = {"messages": [{"content": "private override"}]}
    monkeypatch.setattr(runtime.connections, "model_catalog", lambda cfg, *, offline: {
        "models": [{"id": "writer", "efforts": []}, {"id": "reader", "efforts": ["low", "high"]}]})
    calls = []

    def call(agent):
        calls.append(agent)
        assert agent.tools == []
        assert agent.cfg["model"] == "reader"
        assert agent.cfg["reasoning_effort"] == "high"
        assert "request_extra" not in agent.cfg
        assert "Fixture parent policy" not in agent.prompt
        serialized = json.dumps(agent.items)
        assert "line 4 returns null" in serialized and "Unrelated conversation" not in serialized
        if len(calls) == 2:
            return model_reply(command="echo ran > unexpected.txt")
        return model_reply("Finding: line 4 returns null on empty input.")

    monkeypatch.setattr(Agent, "call_model", call)
    cmd = "--independent --model reader --effort high -- Scope: module A; line 4 returns null"
    result = invoke(ctl, "review", cmd)
    assert "evidence SHA-256" in result and "Finding: line 4" in result
    with pytest.raises(ValueError, match="No tools were run"):
        invoke(ctl, "review", cmd)
    with pytest.raises(ValueError, match="different model"):
        invoke(ctl, "review", cmd.replace("reader", "writer"))
    with pytest.raises(ValueError, match="not advertised"):
        invoke(ctl, "review", cmd.replace("high", "max"))
    assert len(calls) == 2
    assert ctl.agent.cfg["model"] == "writer"
    assert not (ctl.cwd / "unexpected.txt").exists()
    assert not (ctl.dir / "transcript.json").exists()


@pytest.mark.parametrize("override", [False, True], ids=["account-pin", "chat-model-override"])
def test_independent_review_rejects_chat_alias_after_model_resolution(local, monkeypatch, override):
    ctl = local("review-route")
    alias, separate = "gw/gemini-writer@team-a", "gw/gemini-writer@team-b"
    base = "https://gateway.example/v1"
    accounts = {"gw-": "team-a"}
    ctl.agent.cfg.update(provider=providers.CHAT, auth="api_key", api_base=base + "/", accounts=accounts,
                         gateway={"api_base": base, "accounts": accounts}, model="gw-gemini-writer")
    if override:
        ctl.agent.cfg.update(model="gemini-advertised-writer", request_extra={"model": alias})
    monkeypatch.setattr(runtime.connections, "model_catalog", lambda cfg, *, offline: {
        "models": [{"id": model, "efforts": ["high"]} for model in (alias, separate)]})
    parent_provider = runtime.catalogprovider.get(providers.CHAT)
    assert parent_provider.body(ctl.agent)["model"] == alias
    sent = []

    def post(agent, url, headers, body, read_stream):
        sent.append((url, body["model"], body["reasoning_effort"]))
        return {"choices": [{"message": {"content": "Evidence needs a passing test."}, "finish_reason": "stop"}]}

    monkeypatch.setattr(providers, "_post", post)
    with pytest.raises(ValueError, match="same request route"):
        invoke(ctl, "review", f"--independent --model {alias} --effort high -- Evidence")
    assert sent == [] and ctl.agent.meta["model_calls"] == 0
    assert "Evidence needs a passing test." in invoke(
        ctl, "review", f"--independent --model {separate} --effort high -- Evidence")
    assert sent == [(base + "/chat/completions", separate, "high")]
    assert ctl.agent.meta["model_calls"] == 1


def test_goal_uses_desktop_session_profile_model_and_effort(local, monkeypatch):
    template = local("desktop-template")
    base = "https://desktop.example/v1"
    objectives.session.write_settings({"connections": {"fixture": {"name": "Desktop fixture", "config": {
        "provider": providers.CHAT, "api_base": base, "auth": "none", "model": "profile-default",
        "reasoning_effort": "low"}}}})
    monkeypatch.setattr(runtime.connections.providercatalog, "cached_models", lambda cfg: {
        "desktop-choice": {"efforts": ["low", "high"]}} if cfg.get("api_base") == base else None)
    monkeypatch.setattr(control.Controller, "watch", lambda self: None)
    directory = objectives.session.create(template.cwd, interactive=True, web=True)
    ctl = control.Controller(directory, template.cwd)
    ctl.switch_connection("fixture", model="desktop-choice", reasoning_effort="high")
    setup_goal(ctl)
    gate = threading.Event()
    gate.set()
    ctl.agent.tools_gate = gate
    sent = []

    def post(agent, url, headers, body, read_stream):
        sent.append((url, body["model"], body["reasoning_effort"]))
        reply = {"role": "assistant", "content": '{"next":"verify","report":"Fixture checked."}'}
        return {"choices": [{"message": reply, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 3, "cost": 0.01}}

    monkeypatch.setattr(providers, "_post", post)
    assert "awaiting operator verification" in invoke(ctl, "goal", "run")
    assert sent == [(base + "/chat/completions", "desktop-choice", "high")]
    assert ctl.agent.cfg["connection_id"] == "fixture" and ctl.agent.cfg["reasoning_effort"] == "high"
    assert ctl.agent.meta["model_calls"] == 1 and ctl.agent.meta["input_tokens"] == 5
    assert not ctl.agent.items


def test_independent_review_native_fallback_keeps_provider_route(local, monkeypatch):
    ctl = local("native")
    ctl.agent.cfg["api_base"] = "http://127.0.0.1:1/v1"
    monkeypatch.setattr(runtime.connections, "model_catalog", lambda cfg, *, offline: {
        "models": [{"id": "writer", "efforts": []}], "source": "fallback"})
    seen = []

    def call(agent):
        seen.append((agent.cfg["api_base"], agent.cfg["model"]))
        return model_reply("The supplied evidence is insufficient.")

    monkeypatch.setattr(Agent, "call_model", call)
    assert "supplied evidence is insufficient" in invoke(ctl, "review", "--independent --model reader -- Evidence")
    assert seen == [("http://127.0.0.1:1/v1", "reader")]
    ctl.agent.cfg["gateway"] = {"api_base": "http://127.0.0.1:1/v1"}
    with pytest.raises(ValueError, match="not in the session connection's catalog"):
        invoke(ctl, "review", "--independent --model reader -- Evidence")
    assert len(seen) == 1


def test_handoff_copies_only_explicit_fields_to_exact_target_in_same_project(local):
    sender, target, bystander = local("sender"), local("target"), local("bystander")
    other = local("other", sender.cwd.parent / "another-project")
    private = local("private", None)
    data = '{"summary":"Fixture summary","status":"Needs validation","tasks":["Check one file"]}'
    for rejected in (other.dir.name, private.dir.name, "../target", "targ", sender.dir.name):
        with pytest.raises(ValueError):
            invoke(sender, "handoff", f"send {rejected} {data}")
    receipt = invoke(sender, "handoff", f"send target {data}").split()[-1]
    assert not (target.dir / ".state" / "objectives").exists()
    with pytest.raises(ValueError, match="addressed"):
        invoke(bystander, "handoff", f"receive sender {receipt}")
    result = invoke(target, "handoff", f"receive sender {receipt}")
    assert "Fixture summary" in result and "Needs validation" in result and "Check one file" in result
    assert "Unrelated conversation" not in result
    sent_path = sender.dir / ".state" / "objectives" / "sent" / (receipt + ".json")
    sent_path.unlink()
    assert invoke(target, "handoff", f"show {receipt}") == result
    assert all(not (ctl.dir / "transcript.json").exists() for ctl in (sender, target, bystander))


def test_corrupt_record_not_overwritten(local):
    ctl = local("corrupt")
    invoke(ctl, "plan", 'set ["A step"]')
    path = Path(ctl.dir) / ".state" / "objectives" / "plan.json"
    path.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="existing file was kept"):
        invoke(ctl, "plan", 'set ["A different step"]')
    assert path.read_bytes() == b"corrupt"
