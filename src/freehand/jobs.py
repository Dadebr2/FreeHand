"""Short-lived, session-owned background shells for user commands."""
from __future__ import annotations

import base64
import ctypes
import os
import re
import select
import signal
import subprocess
import threading
import time
import uuid
from contextlib import suppress
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from freehand.runtime import osutil, shellenv

MAX_ACTIVE = 4
MAX_RECORDS = 32
MAX_OUTPUT_BYTES = 65536
MAX_COMMAND_BYTES = 8192
ID = re.compile(r"[0-9a-f]{12}")
USAGE = "/jobs start <command> | /jobs status [id] | /jobs output <id> | /jobs cancel <id>"


def _gated_powershell(argv: list[str]) -> list[str]:
    # No user script may run until the parent has assigned PowerShell to the job. The desktop bundles no Python CLI.
    script = base64.b64encode(argv[-1].encode("utf-8")).decode("ascii")
    gate = ("if ([Console]::In.Read() -ne 49) { exit 1 }; "
            ". ([ScriptBlock]::Create([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('"
            + script + "')))); exit 0")
    return [*argv[:-1], gate]


class JobError(ValueError):
    """A message safe to display to the person who requested the job."""


@dataclass
class _Job:
    id: str
    command: str
    state: str = "starting"
    exit_code: int | None = None
    detail: str = ""
    tail: bytearray = field(default_factory=bytearray)
    truncated: bool = False
    stop: threading.Event = field(default_factory=threading.Event)
    worker: threading.Thread | None = None


def _windows_job() -> int:
    # The general shell job permits breakaway. Jobs must keep all descendants and die on host exit.
    kernel = osutil._kernel32
    handle = kernel.CreateJobObjectW(None, None)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    info = osutil._JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
    info.BasicLimitInformation.LimitFlags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not kernel.SetInformationJobObject(handle, osutil._JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                                          ctypes.byref(info), ctypes.sizeof(info)):
        error = ctypes.WinError(ctypes.get_last_error())
        osutil.close_process_job(handle)
        raise error
    return int(handle)


def _exit_probe(proc: subprocess.Popen, waiter: Any) -> bool:
    """Observe exit without reaping the POSIX leader; its PID still anchors the process group."""
    if osutil.IS_WINDOWS:
        return proc.poll() is not None
    if waiter is not None:
        return bool(waiter.control(None, 1, 0))
    return os.waitid(os.P_PID, proc.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None


class JobManager:
    """One instance per controller/session. Contains no session files or transcript mutations."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, _Job] = {}
        self._closed = False

    def start(self, command: str, *, cwd: Path, env_policy: dict | None,
              pre_bash: Callable | None, post_bash: Callable | None) -> str:
        if not command.strip() or "\0" in command:
            raise JobError("Enter a shell command.")
        if len(command.encode("utf-8", "replace")) > MAX_COMMAND_BYTES:
            raise JobError(f"A job command can use up to {MAX_COMMAND_BYTES} UTF-8 bytes.")
        env = osutil.prepare_shell_env(shellenv.filter_env(dict(os.environ), env_policy))
        with self._lock:
            if self._closed:
                raise JobError("This session has closed.")
            active = [j for j in self._jobs.values() if j.state in ("starting", "running")]
            if len(active) >= MAX_ACTIVE:
                raise JobError(f"This session already has {MAX_ACTIVE} active jobs.")
            if len(self._jobs) == MAX_RECORDS:
                del self._jobs[next(key for key, j in self._jobs.items() if j not in active)]
            key = uuid.uuid4().hex[:12]
            while key in self._jobs:
                key = uuid.uuid4().hex[:12]
            job = self._jobs[key] = _Job(key, command)
            job.worker = threading.Thread(target=self._work, args=(job, cwd, env, pre_bash, post_bash),
                                          name="freehand-job", daemon=True)
            try:
                job.worker.start()
            except RuntimeError:
                del self._jobs[key]
                raise JobError("Could not start a job worker.") from None
            return key

    def _find(self, key: str) -> _Job:
        if not ID.fullmatch(key) or key not in self._jobs:
            raise JobError("No such job in this session.")
        return self._jobs[key]

    def status(self, key: str = "") -> list[dict[str, Any]]:
        with self._lock:
            jobs = [self._find(key)] if key else list(reversed(self._jobs.values()))
            return [{"id": j.id, "state": "stopping" if j.stop.is_set() and j.state in ("starting", "running")
                     else j.state, "exit_code": j.exit_code, "detail": j.detail} for j in jobs]

    def output(self, key: str) -> str:
        with self._lock:
            job = self._find(key)
            prefix = "[earlier output truncated]\n" if job.truncated else ""
            return prefix + osutil.normalize_output(job.tail.decode("utf-8", "replace"))

    def cancel(self, key: str) -> bool:
        with self._lock:
            job = self._find(key)
            if job.state not in ("starting", "running") or job.stop.is_set():
                return False
            job.stop.set()
            return True

    def close(self, timeout: float = 3) -> None:
        """Reject new work, signal every job, and wait briefly for process cleanup outside the lock."""
        with self._lock:
            self._closed = True
            workers = []
            for job in self._jobs.values():
                if job.state in ("starting", "running"):
                    job.stop.set()
                    workers.append(job.worker)
        deadline = time.monotonic() + timeout
        for worker in workers:
            if worker is not None and worker is not threading.current_thread():
                worker.join(max(0, deadline - time.monotonic()))

    def _capture(self, job: _Job, pipe: Any, ended: threading.Event) -> None:
        try:
            with pipe:
                while not ended.is_set() or osutil.IS_WINDOWS:
                    if not osutil.IS_WINDOWS and not select.select([pipe], [], [], .05)[0]:
                        continue
                    chunk = os.read(pipe.fileno(), MAX_OUTPUT_BYTES)
                    if not chunk:
                        break
                    with self._lock:
                        job.tail.extend(chunk)
                        if len(job.tail) > MAX_OUTPUT_BYTES:
                            del job.tail[:-MAX_OUTPUT_BYTES]
                            job.truncated = True
        except OSError:
            with self._lock:
                job.truncated = True

    def _execute(self, job: _Job, cwd: Path, env: dict[str, str]) -> tuple[int | None, bool]:
        if job.stop.is_set():
            return None, True
        argv, script = osutil.prepare_shell_command(job.command)
        proc = handle = waiter = reader = None
        ended = threading.Event()
        assigned = False
        try:
            # The command byte limit keeps the Windows shell under its inline limit. Never use a policy-bypass file.
            if script is not None:
                raise OSError("background shell requires inline execution")
            windows = osutil.IS_WINDOWS
            if windows:
                handle = _windows_job()
            elif not hasattr(os, "waitid"):
                waiter = select.kqueue()
            with self._lock:
                if job.stop.is_set():
                    return None, True
                proc = subprocess.Popen(_gated_powershell(argv) if windows else argv,
                                        cwd=cwd, env=env, stdin=subprocess.PIPE if windows else subprocess.DEVNULL,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **osutil.popen_group_kwargs())
                if windows:
                    assigned = osutil.assign_process_job(handle, proc)
                    if not assigned:
                        raise OSError("failed to contain background shell")
                    assert proc.stdin is not None
                    with proc.stdin:
                        proc.stdin.write(b"1")
                job.state = "running"
            assert proc.stdout is not None
            reader = threading.Thread(target=self._capture, args=(job, proc.stdout, ended),
                                      name="freehand-job-output", daemon=True)
            reader.start()
            if waiter is not None:
                try:
                    waiter.control([select.kevent(proc.pid, filter=select.KQ_FILTER_PROC,
                                                  flags=select.KQ_EV_ADD, fflags=select.KQ_NOTE_EXIT)], 0)
                except ProcessLookupError:
                    # A fast leader can already be a zombie when kqueue registers.
                    exited = True
                else:
                    exited = False
            else:
                exited = False
            while not exited and not _exit_probe(proc, waiter) and not job.stop.wait(.05):
                pass
        finally:
            if proc is not None:
                if osutil.IS_WINDOWS:
                    osutil.close_process_job(handle)  # also stops descendants after a normal shell exit
                    handle = None
                    if not assigned:
                        proc.kill()  # the gate never received a command
                else:
                    with suppress(ProcessLookupError):
                        os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
                if reader is not None and reader.ident is not None:
                    reader.join(.25)  # allow buffered output to drain; escaped POSIX children cannot hold us open
                    ended.set()
                    reader.join(.15)
                elif proc.stdout is not None:
                    proc.stdout.close()
                if proc.stdin is not None:
                    proc.stdin.close()
            osutil.close_process_job(handle)
            if waiter is not None:
                waiter.close()
            if script is not None:
                script.unlink(missing_ok=True)
        return proc.returncode, job.stop.is_set()

    def _work(self, job: _Job, cwd: Path, env: dict[str, str], pre: Callable | None, post: Callable | None) -> None:
        rc = None
        detail = ""
        state = "failed"
        try:
            if job.stop.is_set():
                state = "cancelled"
                return
            try:
                denied = pre(job.command) if pre is not None else None
            except Exception:
                denied = "The pre-bash hook could not approve this command."
            if job.stop.is_set():
                state = "cancelled"
            elif denied:
                state, detail = "blocked", str(denied)[:500]
            else:
                started = time.monotonic()
                rc, stopped = self._execute(job, cwd, env)
                state = "cancelled" if stopped else ("succeeded" if rc == 0 else "failed")
                if rc is not None and post is not None:
                    with suppress(Exception):  # observational, as in the model's shell path
                        post(job.command, rc, time.monotonic() - started)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            detail = "Could not run the background shell with process containment."
        finally:
            with self._lock:
                job.command = ""
                job.exit_code, job.detail, job.state = rc, detail, state


def parse(text: str) -> str | None:
    """Call on raw user text, before project command expansion and provider dispatch."""
    parts = text.strip().split(maxsplit=1)
    if parts and parts[0].lower() == "/jobs":
        return parts[1] if len(parts) == 2 else ""
    return None


def run_local(ctl: Any, args: str, *, may_start: bool) -> str:
    """Execute a user-only action. The transport must pass its existing foreground shell admission decision."""
    parts = args.split(maxsplit=1)
    action = parts[0].lower() if parts else "status"
    value = parts[1].strip() if len(parts) == 2 else ""
    if action == "start":
        with ctl.lock:
            if ctl.closed or not may_start or not ctl.agent.tools or ctl.locked_elsewhere():
                raise JobError("Background shell is unavailable in this session.")
            if getattr(ctl, "shell_proc", None) is not None or (ctl.busy and getattr(ctl, "_local_running", False)):
                raise JobError("Wait for the foreground shell or local command to finish.")
            key = ctl.jobs.start(value, cwd=Path(ctl.agent.cfg.get("workdir") or ctl.cwd),
                                 env_policy=ctl.agent.cfg.get("shell_environment_policy"),
                                 pre_bash=ctl.agent.pre_bash_hook, post_bash=ctl.agent.post_bash_hook)
        return f"Job {key} accepted. Use /jobs status {key} or /jobs output {key}."
    if action == "status":
        lines = []
        for entry in ctl.jobs.status(value):
            suffix = "" if entry["exit_code"] is None else f" (exit {entry['exit_code']})"
            detail = f" · {entry['detail']}" if entry["detail"] else ""
            lines.append(f"{entry['id']} · {entry['state']}{suffix}{detail}")
        return "\n".join(lines) or "No jobs in this session."
    if action == "output" and value:
        return ctl.jobs.output(value) or "No output yet."
    if action == "cancel" and value:
        return f"Cancellation requested for {value}." if ctl.jobs.cancel(value) else f"Job {value} is not running."
    raise JobError(USAGE)
