"""Offline job tests; use the real OS shell and process containment."""
from __future__ import annotations

import ctypes
import os
import shlex
import signal
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from freehand import jobs
from freehand.runtime import osutil


@pytest.fixture
def manager():
    with_manager = jobs.JobManager()
    try:
        yield with_manager
    finally:
        with_manager.close()


def python_command(code: str) -> str:
    if os.name == "nt":
        return "& " + osutil.quote_shell_arg(sys.executable) + " -B -c " + osutil.quote_shell_arg(code)
    return "exec " + shlex.join([sys.executable, "-B", "-c", code])


def wait_for(check, timeout=12):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = check()
        if result:
            return result
        time.sleep(.02)
    pytest.fail("Expected job transition did not happen")


def receipt(manager, key):
    current = manager.status(key)[0]
    return current if current["state"] not in {"starting", "running", "stopping"} else None


def start(manager, cwd, code, *, pre=None, post=None, policy=None):
    return manager.start(python_command(code), cwd=cwd, env_policy=policy, pre_bash=pre, post_bash=post)


def test_output_is_bounded_incremental_and_preserves_exit_and_hook(manager, tmp_path, monkeypatch):
    monkeypatch.setenv("FH_JOB_EXCLUDED_TEST", "filtered sample")
    checked = []
    code = ("import os,sys; print('filtered=' + str('FH_JOB_EXCLUDED_TEST' not in os.environ), flush=True); "
            "print('x' * 100000); print('last line', file=sys.stderr, flush=True); sys.exit(7)")
    key = start(manager, tmp_path, code, pre=lambda cmd: checked.append(("pre", cmd)),
                post=lambda cmd, rc, _: checked.append(("post", cmd, rc)),
                policy={"exclude": ["FH_JOB_EXCLUDED_TEST"]})
    got = wait_for(lambda: receipt(manager, key))
    assert got["state"] == "failed" and got["exit_code"] == 7
    assert checked == [("pre", python_command(code)), ("post", python_command(code), 7)]
    out = manager.output(key)
    assert out.startswith("[earlier output truncated]\n")
    assert "last line" in out
    assert len(out) <= jobs.MAX_OUTPUT_BYTES + 30
    key = start(manager, tmp_path, "import os; print('FH_JOB_EXCLUDED_TEST' in os.environ)",
                policy={"exclude": ["FH_JOB_EXCLUDED_TEST"]})
    wait_for(lambda: receipt(manager, key))
    assert manager.output(key).strip() == "False"


def test_cancel_before_hook_returns_never_launches(manager, tmp_path):
    entered, release = threading.Event(), threading.Event()
    launched = tmp_path / "launched"

    def pre(_):
        entered.set()
        release.wait(10)

    key = start(manager, tmp_path, f"from pathlib import Path; Path({str(launched)!r}).touch()", pre=pre)
    try:
        assert entered.wait(5)
        assert manager.cancel(key)
        assert manager.status(key)[0]["state"] == "stopping"
    finally:
        release.set()
    assert wait_for(lambda: receipt(manager, key))["state"] == "cancelled"
    assert not launched.exists()


def test_denied_hook_and_session_policy_and_id_scope(manager, tmp_path):
    another = jobs.JobManager()
    key = start(manager, tmp_path, "raise AssertionError('must not execute')", pre=lambda _: "policy guard")
    assert wait_for(lambda: receipt(manager, key))["detail"] == "policy guard"
    assert manager.status(key)[0]["state"] == "blocked"
    for access in (another.output, another.status, another.cancel):
        with pytest.raises(jobs.JobError, match="No such job"):
            access(key)
    ctl = SimpleNamespace(jobs=manager, lock=threading.Lock(), closed=False, busy=False, cwd=tmp_path,
                          agent=SimpleNamespace(tools=[{}]), locked_elsewhere=lambda: False)
    with pytest.raises(jobs.JobError, match="unavailable"):
        jobs.run_local(ctl, "start any command", may_start=False)
    ctl.locked_elsewhere = lambda: True
    with pytest.raises(jobs.JobError, match="unavailable"):
        jobs.run_local(ctl, "start any command", may_start=True)
    ctl.locked_elsewhere = lambda: False
    ctl.shell_proc = []
    with pytest.raises(jobs.JobError, match="foreground shell"):
        jobs.run_local(ctl, "start any command", may_start=True)
    assert "blocked" in jobs.run_local(ctl, f"status {key}", may_start=False)
    assert jobs.parse("/JoBs\tstart echo a\necho b") == "start echo a\necho b"
    assert jobs.parse("/jobs-extra") is None


def process_alive(pid):
    if os.name == "nt":
        kernel = osutil._kernel32
        wait = kernel.WaitForSingleObject
        wait.argtypes = [ctypes.wintypes.HANDLE, ctypes.wintypes.DWORD]
        wait.restype = ctypes.wintypes.DWORD
        handle = kernel.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
        if not handle:
            return False
        try:
            return wait(handle, 0) == 258  # WAIT_TIMEOUT means the process has not exited
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        # PID 1 in minimal Linux containers may not promptly collect an already-dead orphan.
        stat = Path(f"/proc/{pid}/stat")
        return not stat.exists() or stat.read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except ProcessLookupError:
        return False
    except FileNotFoundError:
        return False


@pytest.mark.parametrize("ending", ["cancel", "exit", "close"])
def test_descendant_with_open_output_does_not_survive_job(manager, tmp_path, ending):
    release = tmp_path / "release"
    gate = (f"from pathlib import Path; import time; p=Path({str(release)!r}); "
            "end=time.monotonic()+20;\nwhile not p.exists() and time.monotonic()<end: time.sleep(.02)")
    code = ("import subprocess,sys; "
            "kw={'creationflags': subprocess.CREATE_NO_WINDOW} if sys.platform=='win32' else {}; "
            "child=subprocess.Popen([sys.executable,'-B','-c','import time; time.sleep(25)'], **kw); "
            "print(child.pid, flush=True); " + gate)
    key = start(manager, tmp_path, code)
    child = int(wait_for(lambda: manager.output(key).strip().isdigit() and manager.output(key).strip()))
    try:
        assert process_alive(child)
        if ending == "exit":
            release.touch()
        elif ending == "close":
            manager.close()
        else:
            assert manager.cancel(key)
        final = wait_for(lambda: receipt(manager, key))
        assert final["state"] == ("succeeded" if ending == "exit" else "cancelled")
        wait_for(lambda: not process_alive(child), timeout=4)
    finally:
        if process_alive(child):
            os.kill(child, signal.SIGTERM)


@pytest.mark.skipif(os.name != "nt", reason="Windows assignment gate")
def test_windows_assignment_failure_does_not_execute(manager, tmp_path, monkeypatch):
    monkeypatch.setattr(osutil, "assign_process_job", lambda *_: False)
    marker = tmp_path / "launched"
    key = start(manager, tmp_path, f"from pathlib import Path; Path({str(marker)!r}).touch()")
    assert wait_for(lambda: receipt(manager, key))["state"] == "failed"
    assert not marker.exists()


def test_active_limit_and_close_refuse_new_work(manager, tmp_path):
    gate = threading.Event()
    try:
        for _ in range(jobs.MAX_ACTIVE):
            start(manager, tmp_path, "pass", pre=lambda _: gate.wait(10) and None)
        with pytest.raises(jobs.JobError, match="active jobs"):
            start(manager, tmp_path, "pass")
        manager.close(timeout=0)
        with pytest.raises(jobs.JobError, match="closed"):
            start(manager, tmp_path, "pass")
    finally:
        gate.set()
