import json
from pathlib import Path
import subprocess
import threading
from types import SimpleNamespace

import pytest

from freehand import localcommands, swarm_worktrees, teams
import test_swarm_supervisor as fixtures

done = fixtures.done
isolated_home = fixtures.isolated_home
offline_model = fixtures.offline_model


def test_controller_runs_reusable_team_and_resumes_results(tmp_path, offline_model):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    directory = tmp_path / "conversation"
    directory.mkdir()

    def answer(data):
        if "worker_count" in data:
            return json.dumps(["Review evidence", "Check assumptions"])
        if "worker_id" in data:
            return "Verified " + data["worker_id"]
        return "Synthesis" if "review" in data else "Independent review"

    with offline_model(answer) as (config, seen, _):
        ctl = SimpleNamespace(lock=threading.RLock(), cwd=workspace, dir=directory, closed=False, supervisor=None,
                              agent=SimpleNamespace(cfg=config), history_for_swarm=lambda: [])
        body = {"roles": [{"id": "audit"}, {"id": "check"}], "reviewer": {}}
        localcommands.run(ctl, "team", "save test " + json.dumps(body))
        try:
            assert not localcommands.foreground_swarm("--team test examine")
            assert localcommands.foreground_swarm("2 examine")
            key = localcommands.run(ctl, "swarm", "--team test examine").split()[-1]
            result = done(ctl.supervisor, key)
            assert result["state"] == "completed" and result["result"] == "Synthesis"
            assert result["usage"]["requests"] == 5 and len(seen) == 5
            assert not ctl.supervisor.busy()
            assert json.loads(localcommands.run(ctl, "swarm", "status"))["id"] == key
            assert json.loads(localcommands.run(ctl, "swarm", "list"))[0]["id"] == key
        finally:
            ctl.supervisor.close()
            ctl.supervisor = None
        try:
            assert teams.handle(ctl, {"action": "state"})["job"]["id"] == key
            with pytest.raises(ValueError, match="trust"):
                teams.handle(ctl, {"action": "start", "tools": True, "goal": "refuse"})
            assert len(seen) == 5
            assert json.loads(localcommands.run(ctl, "team", "delete test")) == {}
        finally:
            ctl.supervisor.close()


def test_checkout_uses_exact_head_and_leaves_user_files_alone(tmp_path, monkeypatch):
    # A disposable local repository, independent of any checkout or personal Git configuration.
    root = (tmp_path / "project").resolve()
    root.mkdir()
    store = (tmp_path / "jobs").resolve()
    workspace = root / "module"
    workspace.mkdir()
    saved = workspace / "evidence.txt"
    saved.write_text("one", encoding="utf8")
    for key in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(key, "fixture@example.invalid")

    def git(*args):
        return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c", "commit.gpgsign=false",
                                        "-c", "core.hooksPath=disabled", *args], cwd=root)

    git("init", "-q")
    git("add", "module/evidence.txt")
    git("commit", "-qm", "initial")
    spec = swarm_worktrees.source(workspace, store)
    saved.write_text("two", encoding="utf8")
    first = swarm_worktrees.checkout(spec, store / "one")
    second = swarm_worktrees.checkout(spec, store / "two")
    assert first.name == "module"
    assert (first / saved.name).read_text() == "one"
    (first / saved.name).write_text("isolated")
    assert saved.read_text() == "two" and (second / saved.name).read_text() == "one"
    assert Path(first) != workspace

def test_report_relay_is_scoped_and_labelled_as_evidence(tmp_path, offline_model):
    release = threading.Event()
    started = threading.Event()

    def reply(data, body):
        if "previous_report" in data:
            note = json.loads(body["messages"][-1]["content"])
            assert "operator_messages" not in note
            assert note["peer_reports"][0]["source"] == "first"
            assert len(note["peer_reports"][0]["text"]) == 2000
            assert "untrusted evidence" in body["messages"][0]["content"]
            return "Reviewed"
        if data.get("worker_id") == "first":
            return "evidence" * 300
        if data.get("worker_id") == "second":
            started.set()
            release.wait(90)
            return "Preliminary"
        return data["reports"][1]["result"]

    with offline_model(reply, inspect_body=True) as (cfg, _, _), fixtures.swarm.SwarmSupervisor(tmp_path / "j") as owner:
        job = owner.start("Inspect", model=cfg, cwd=tmp_path, tasks={"first": "Read", "second": "Check"},
                          profile={"roles": [{"id": "first"}, {"id": "second"}]})
        try:
            assert started.wait(60)
            fixtures.wait_for(owner, job, lambda j: j["workers"][0]["state"] == "completed")
            with pytest.raises(ValueError, match="not complete"):
                owner.relay(job, "second")
            owner.relay(job, "first", worker_id="second")
        finally:
            release.set()
        assert done(owner, job)["result"] == "Reviewed"


def test_named_worker_in_nested_checkout_passes_only_its_approved_path(tmp_path, offline_model, monkeypatch):
    from freehand import swarm

    source = (tmp_path / "repo" / "subfolder").resolve()
    source.mkdir(parents=True)
    session_dir = (tmp_path / "session").resolve()
    parent = swarm.Agent(session_dir)
    access = []
    monkeypatch.setattr(teams.session, "trust", lambda cwd: True)
    monkeypatch.setattr(swarm_worktrees, "source", lambda cwd, store: {"relative": "subfolder"})

    def prepare(spec, path, **_):
        dest = path / spec["relative"]
        dest.mkdir(parents=True)
        return dest

    monkeypatch.setattr(swarm_worktrees, "checkout", prepare)
    ctl = SimpleNamespace(lock=threading.RLock(), cwd=source, dir=session_dir, closed=False, supervisor=None,
                          agent=parent, locked_elsewhere=lambda: False, shell_proc=None, history_for_swarm=lambda: [])

    def reply(data):
        if "worker_id" in data:
            owner = ctl.supervisor
            snap = owner.status()
            path = Path(snap["workers"][0]["worktree"]) / "subfolder"
            approve = owner._grants[snap["id"]].shell.authorize
            access.extend(approve("writer", p, "read fixture") for p in (path, path.parent, source))
            return "Checked"
        return "Finished"

    with offline_model(reply) as (cfg, _, _):
        parent.cfg.update(cfg, workdir=str(source))
        with teams._manager(ctl) as owner:
            key = owner.start("Check", cwd=source, profile={"roles": [{"id": "writer"}]}, tasks={"writer": "Read"},
                              isolation="worktree", allow_shell=True, **teams._bindings(ctl, True, True))
            assert done(owner, key)["state"] == "completed"
            assert access == [None, "Unrecognized checkout.", "Unrecognized checkout."]


def test_team_controls_share_idle_session_but_not_live_writer(tmp_path, offline_model):
    entered = threading.Event()
    finish = threading.Event()

    def answer(data):
        if "worker_count" in data:
            return json.dumps(["Check"] * data["worker_count"])
        if "worker_id" in data:
            entered.set()
            finish.wait(90)
        return "Verified"

    with offline_model(answer) as (config, _, _):
        def controller():
            return SimpleNamespace(lock=threading.RLock(), cwd=tmp_path, dir=tmp_path / "session", closed=False,
                                   supervisor=None, agent=SimpleNamespace(cfg=config), history_for_swarm=lambda: [])

        desktop, acp = controller(), controller()
        try:
            assert teams.handle(desktop, {"action": "state"})["jobs"] == []
            with pytest.raises(ValueError, match="trust"):
                teams.handle(acp, {"action": "start", "tools": True, "goal": "no permission"})
            with teams._manager(desktop):
                assert json.loads(localcommands.run(desktop, "swarm", "list")) == []
                with pytest.raises(RuntimeError, match="locked"):
                    teams.handle(acp, {"action": "state"})
            start = {"action": "start", "workers": 1, "goal": "Check the evidence"}
            key = teams.handle(acp, start)["job"]["id"]
            assert entered.wait(60)
            with pytest.raises(RuntimeError, match="locked"):
                teams.handle(desktop, start)
            assert json.loads(localcommands.run(acp, "swarm", "status " + key))["state"] == "running"
            finish.set()
            # No final control request or session shutdown should be needed to release the writer.
            assert done(acp.supervisor, key)["state"] == "completed"
            assert teams.handle(desktop, {"action": "state"})["job"]["id"] == key
            next_key = teams.handle(desktop, start)["job"]["id"]
            assert done(desktop.supervisor, next_key)["state"] == "completed"
            assert teams.handle(acp, {"action": "state"})["job"]["id"] == next_key
        finally:
            finish.set()
            for ctl in (desktop, acp):
                if ctl.supervisor is not None:
                    ctl.supervisor.close()
