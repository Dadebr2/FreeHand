"""Opt-in model schedules in one Freehand profile. Hosts own command routing and tick lifecycle."""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import datetime
import json
import os
from pathlib import Path
import re
import secrets
from typing import Any, Callable, Iterator
import unicodedata

from freehand.runtime import osutil
from freehand.schedules_time import ScheduleError, UTC, calendar_at, iso, last_due, next_at, rule, timestamp, zone

COMMAND = "/automate"
HELP = ("/automate preview <once ISO | every 5m | daily HH:MM | weekly mon HH:MM> "
        "[--tz ZONE] [--missed skip|latest] [--tool scheduled_time] -- PROMPT\n"
        "/automate confirm TOKEN | status [ID] | history [ID] | pause ID | resume ID | cancel ID")
PROMPT_LIMIT = 4000
REPLY_LIMIT = 4000
HISTORY_LIMIT = 20
MAX_JOBS = 64
PREVIEW_TTL = 600
ON_TIME = 90
LATEST_WINDOW = 3600
TOOL = "scheduled_time"


@dataclass(frozen=True)
class Binding:
    """Public target labels and an opaque policy identity from the trusted host."""

    provider: str
    model: str
    destination: str
    revision: str
    auth_kind: str = "unspecified"


@dataclass(frozen=True)
class Run:
    schedule_id: str
    cwd: Path
    binding: Binding
    prompt: str
    tools: tuple[str, ...]
    due: int
    zone_name: str

    @property
    def occurrence_id(self) -> str:
        return f"{self.schedule_id}:{self.due}"


class BindingChanged(ScheduleError):
    """Trust or configuration could not be revalidated for this run."""


def is_command(text: str) -> bool:
    words = text.lstrip().split(maxsplit=1)
    return bool(words and words[0] == COMMAND)


def display(text: str) -> str:
    return "".join(c if c in "\n\t" or not unicodedata.category(c).startswith("C") else f"\\u{{{ord(c):04x}}}"
                   for c in text)


def parse_preview(body: str) -> tuple[dict[str, Any], str, tuple[str, ...], str]:
    split = re.split(r"(?:^|\s)--(?=\s|$)", body, maxsplit=1)
    if len(split) != 2 or not (prompt := split[1].strip()):
        raise ScheduleError("End the schedule options with -- followed by the task prompt.")
    if len(prompt) > PROMPT_LIMIT or "\x00" in prompt:
        raise ScheduleError(f"The prompt must be at most {PROMPT_LIMIT} characters with no NUL bytes.")
    words = split[0].split()
    positional = []
    opts = {}
    while words and not words[0].startswith("--"):
        positional.append(words.pop(0))
    while words:
        if len(words) < 2 or words[0] not in ("--tz", "--missed", "--tool") or words[0] in opts:
            raise ScheduleError("Use each of --tz, --missed and --tool at most once, with a value.")
        key, value, *words = words
        opts[key] = value
    missed = opts.get("--missed", "skip")
    if not positional or missed not in ("skip", "latest") or opts.get("--tool", TOOL) != TOOL:
        raise ScheduleError(HELP)
    return rule(positional, opts.get("--tz")), missed, (TOOL,) if "--tool" in opts else (), prompt


class Schedules:
    """A profile store and one-at-a-time runner. Construction and an empty tick do not write anything.

    resolve must obtain fresh host trust and effective configuration, or refuse. dispatch must
    use only the approved target and the capabilities on Run. It must synchronously return the reply.
    """

    def __init__(self, profile: Path, resolve: Callable[[Path], Binding], dispatch: Callable[[Run], str], *,
                 clock: Callable[[], datetime] = lambda: datetime.now(UTC), require_session: bool = False) -> None:
        self.path = profile / "schedules.json"
        self.lock = profile / "schedules.lock"
        self.runner = profile / "schedules-runner.lock"
        self.resolve = resolve
        self.dispatch = dispatch
        self.clock = clock
        self.require_session = require_session

    def _now(self) -> int:
        return timestamp(self.clock())

    def _binding(self, cwd: Path) -> Binding:
        try:
            binding = self.resolve(cwd)
            if not isinstance(binding, Binding) or not all(isinstance(v, str) and v for v in asdict(binding).values()):
                raise ValueError
            return binding
        except ScheduleError:
            raise
        except Exception:
            raise BindingChanged("Project trust or the model connection could not be verified.") from None

    @contextmanager
    def _state(self, *, write: bool = False) -> Iterator[dict[str, Any]]:
        state: dict[str, Any] = {"version": 1, "previews": {}, "jobs": {}}
        if not write and not self.path.exists():
            yield state
            return
        with osutil.file_lock(self.lock):
            try:
                data = json.loads(self.path.read_text(encoding="utf-8"))
            except FileNotFoundError:
                pass
            except (UnicodeError, ValueError):
                raise ScheduleError("Schedule data is invalid; restore it before continuing.") from None
            else:
                if (not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1
                        or any(not isinstance(data.get(key), dict) for key in ("previews", "jobs"))):
                    raise ScheduleError("Schedule data format is invalid or unsupported.")
                state = data
            before = deepcopy(state) if write else None
            try:
                yield state
            except (KeyError, TypeError, IndexError, OverflowError):
                raise ScheduleError("Schedule data format is invalid or unsupported.") from None
            if write and state != before:
                osutil.atomic_write_text(self.path, self._encode(state), private=True, fsync=True)
                # Persist the rename before sending on systems with directory fsync.
                if not osutil.IS_WINDOWS:
                    fd = os.open(self.path.parent, os.O_RDONLY)
                    try:
                        os.fsync(fd)
                    finally:
                        os.close(fd)

    @staticmethod
    def _encode(state: dict[str, Any]) -> str:
        return json.dumps(state, ensure_ascii=True, allow_nan=False, separators=(",", ":"))

    @staticmethod
    def _job(state: dict[str, Any], ident: str) -> dict[str, Any]:
        try:
            return state["jobs"][ident]
        except KeyError:
            raise ScheduleError("Schedule ID not found. Use /automate status.") from None

    def _preview(self, body: str, cwd: Path, session_id: str | None) -> str:
        spec, missed, tools, prompt = parse_preview(body)
        cwd = cwd.resolve(strict=True)
        binding = self._binding(cwd)
        with self._state(write=True) as state:
            now = self._now()
            due = next_at(spec, now)
            if due is None:
                raise ScheduleError("A one-off schedule must be in the future.")
            previews = state["previews"]
            for key, old in list(previews.items()):
                if old["expires"] <= now:
                    del previews[key]
            if len(previews) >= MAX_JOBS:
                raise ScheduleError("Too many pending previews. Try again after older previews expire.")
            # Keep exactly the previewed interval anchor when the user confirms.
            token = secrets.token_hex(16)
            previews[token] = {"spec": spec, "missed": missed, "tools": tools, "prompt": prompt, "cwd": str(cwd),
                               "binding": asdict(binding), "next": due, "expires": now + PREVIEW_TTL,
                               "session_id": session_id}
        return (f"Preview only\n{self._details(previews[token])}\n\nPrompt:\n{display(prompt)}\n\n"
                f"To enable: /automate confirm {token}\nExpires {iso(now + PREVIEW_TTL)} or at the first run time.")

    def _confirm(self, token: str, cwd: Path, session_id: str | None) -> str:
        if not self.path.exists():
            raise ScheduleError("No pending preview. Create a new preview.")
        with self._state(write=True) as state:
            preview = state["previews"].get(token)
            now = self._now()
            if not preview or now >= min(preview["expires"], preview["next"]):
                raise ScheduleError("Preview expired, already used, or unknown. Create a new preview.")
            if ("session_id" not in preview or preview["session_id"] != session_id
                    or cwd.resolve(strict=True) != Path(preview["cwd"])):
                raise ScheduleError("Confirm from the same session and project folder that created the preview.")
            if asdict(self._binding(Path(preview["cwd"]))) != preview["binding"]:
                raise BindingChanged("Target changed since preview. Create a new preview.")
            now = self._now()
            if now >= min(preview["expires"], preview["next"]):
                raise ScheduleError("Preview expired. Create a new preview.")
            jobs = state["jobs"]
            if len(jobs) >= MAX_JOBS:
                terminal = next((ident for ident, job in jobs.items() if job["state"] in ("finished", "cancelled")
                                 and all(run["status"] != "running" for run in job["history"])), None)
                if terminal is None:
                    raise ScheduleError("Schedule limit reached. Cancel a schedule before adding another.")
                del jobs[terminal]
            ident = secrets.token_hex(8)
            job = {**state["previews"].pop(token), "state": "active", "history": []}
            del job["expires"], job["session_id"]
            jobs[ident] = job
        return f"Enabled {ident}. Next: {self._when(job, job['next'])}."

    @staticmethod
    def _when(job: dict[str, Any], due: int) -> str:
        try:
            local = iso(due, zone(job["spec"]["zone"]))
        except ScheduleError:
            return iso(due) + " (local zone unavailable)"
        return f"{local} [{job['spec']['zone']}] / {iso(due)} UTC"

    @classmethod
    def _details(cls, job: dict[str, Any]) -> str:
        b = job["binding"]
        spec = job["spec"]
        timing = {"every": f"every {spec.get('seconds')} seconds", "once": "one time",
                  "daily": f"daily at {spec.get('time')}",
                  "weekly": (f"weekly on {('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')[spec['weekday']]} "
                             f"at {spec.get('time')}" if spec["kind"] == "weekly" else "")}
        due = cls._when(job, job["next"]) if job["next"] is not None else "none"
        return (f"Schedule: {timing[spec['kind']]}\nNext: {due}\n"
                f"Project: {display(job['cwd'])}\nModel: {display(b['model'])} ({display(b['provider'])})\n"
                f"Destination: {display(b['destination'])}\n"
                f"Authentication: {display(b.get('auth_kind', 'unspecified'))}\nMissed: {job['missed']}\n"
                f"Tools: {', '.join(job['tools']) or 'none'}")

    def _listing(self, action: str, ident: str | None) -> str:
        with self._state() as state:
            jobs = [(ident, self._job(state, ident))] if ident is not None else list(state["jobs"].items())
        if action == "status":
            if ident is not None:
                job = jobs[0][1]
                return f"{ident}: {job['state']}\n{self._details(job)}\n\nPrompt:\n{display(job['prompt'])}"
            return "\n".join(f"{key}: {job['state']}" +
                             (f" · next {self._when(job, job['next'])}" if job["state"] == "active" else "")
                             for key, job in jobs) or "No schedules."
        recent = sorted(((key, row) for key, job in jobs for row in reversed(job["history"])),
                        key=lambda pair: pair[1]["recorded"], reverse=True)[:10]
        return "\n\n".join(f"{key} · {iso(row['due'])} UTC · {row['status']}"
                           + (f"\n{row['detail']}" if row.get("detail") else "")
                           for key, row in recent) or "No runs recorded."

    def _change(self, action: str, ident: str) -> str:
        if not self.path.exists():
            raise ScheduleError("No schedules.")
        with self._state(write=True) as state:
            job = self._job(state, ident)
            previous = job["state"]
            if action == "cancel" and previous in ("active", "paused", "blocked"):
                job.update(state="cancelled", next=None)
            elif action == "pause" and previous == "active":
                job["state"] = "paused"
            elif action == "resume" and previous == "paused":
                if asdict(self._binding(Path(job["cwd"]))) != job["binding"]:
                    raise BindingChanged("Target changed. Cancel this task and confirm a new preview.")
                now = self._now()
                due = job["next"] if job["next"] > now else next_at(job["spec"], now, job["next"])
                if due is None:
                    job.update(state="finished", next=None)
                    self._record(job, job["spec"]["at"], now, "missed", "The one-off date passed while paused.")
                else:
                    job.update(state="active", next=due)
            elif previous != {"cancel": "cancelled", "pause": "paused", "resume": "active"}[action]:
                raise ScheduleError(f"Cannot {action} a {previous} schedule.")
        return f"{ident}: {job['state']}. A run already claimed may finish."

    def command(self, text: str, cwd: Path, *, session_id: str | None = None) -> str | None:
        """Handle literal user text locally. Hosts pass a stable session ID for preview and confirm."""
        if not is_command(text):
            return None
        args = text.strip().split(maxsplit=2)
        if len(args) < 2 or args[1] == "help":
            return HELP
        action = args[1]
        value = args[2] if len(args) == 3 else ""
        if action in ("preview", "confirm") and (self.require_session or session_id is not None):
            if not isinstance(session_id, str) or not session_id.strip():
                raise ScheduleError("An active session is required to preview or confirm a schedule.")
        if action == "preview":
            return self._preview(value, cwd, session_id)
        if action in ("status", "history") and (not value or re.fullmatch(r"[0-9a-f]{16}", value)):
            return self._listing(action, value or None)
        if action == "confirm" and re.fullmatch(r"[0-9a-f]{32}", value):
            return self._confirm(value, cwd, session_id)
        if action in ("pause", "resume", "cancel") and re.fullmatch(r"[0-9a-f]{16}", value):
            return self._change(action, value)
        raise ScheduleError(HELP)

    @staticmethod
    def _record(job: dict[str, Any], due: int, now: int, status: str, detail: str = "") -> dict[str, Any]:
        row = {"due": due, "recorded": now, "status": status, "detail": detail}
        job["history"].append(row)
        del job["history"][:-HISTORY_LIMIT]
        return row

    def _claim(self) -> Run | None:
        with self._state(write=True) as state:
            now = self._now()
            previews = state["previews"]
            for key, preview in list(previews.items()):
                if now >= min(preview["expires"], preview["next"]):
                    del previews[key]
            jobs = state["jobs"]
            for job in jobs.values():
                for row in job["history"]:
                    if row["status"] == "running":
                        row.update(status="unknown", detail="Service stopped after the claim. This run is not retried.")
            ready = sorted((job["next"], key) for key, job in jobs.items()
                           if job["state"] == "active" and job["next"] <= now)
            for due, ident in ready:
                job = jobs[ident]
                spec = job["spec"]
                try:
                    binding = self._binding(Path(job["cwd"]))
                    if asdict(binding) != job["binding"]:
                        raise BindingChanged("Approved target settings changed.")
                    now = self._now()
                    if now < due:  # Wall clock moved back during validation.
                        continue
                    if (job["missed"] not in ("skip", "latest") or job["tools"] not in ([], [TOOL])
                            or spec["kind"] not in ("once", "every", "daily", "weekly")
                            or not isinstance(job["prompt"], str) or not 0 < len(job["prompt"]) <= PROMPT_LIMIT):
                        raise ScheduleError("Saved schedule options are invalid.")
                    zone(spec["zone"])
                    if spec["kind"] in ("daily", "weekly") and calendar_at(spec, due, future=False) != due:
                        raise ScheduleError("Time zone rules changed.")
                    latest = last_due(spec, due, now)
                    following = next_at(spec, now, due)
                except ScheduleError:
                    job["state"] = "blocked"
                    self._record(job, due, now, "blocked", "Trust, target or time zone changed. Confirm a new task.")
                    continue
                job.update(next=following, state="finished" if following is None else "active")
                window = ON_TIME if job["missed"] == "skip" else LATEST_WINDOW
                if latest != due or now - latest > window:
                    through = "through" if now - latest > window else "before"
                    self._record(job, due, now, "missed", f"Occurrences {through} {iso(latest)} UTC were skipped.")
                if now - latest <= window:
                    self._record(job, latest, now, "running")
                    return Run(ident, Path(job["cwd"]), binding, job["prompt"],
                               tuple(job["tools"]), latest, spec["zone"])
        return None

    def tick(self) -> str | None:
        """Process at most one model run. Concurrent hosts never own the same dispatch slot."""
        if not self.path.exists():
            return None
        with ExitStack() as stack:
            try:
                stack.enter_context(osutil.file_lock(self.runner, blocking=False))
            except BlockingIOError:
                return None
            run = self._claim()  # Commit the claim and next cursor before calling dispatch.
            if run is None:
                return None
            try:
                if self._binding(run.cwd) != run.binding:
                    raise BindingChanged("Target changed after claim.")
                result = self.dispatch(run)
                if not isinstance(result, str) or not result.strip():
                    raise ValueError("No result")
                outcome, detail = "completed", display(result[:REPLY_LIMIT])[:REPLY_LIMIT]
            except BindingChanged:
                outcome, detail = "blocked", "Trust or target settings changed. Confirm a new task."
            except Exception:
                # Provider exceptions may contain request details. Do not store or present them here.
                outcome, detail = "failed", "Model run did not return a result. This occurrence is not retried."
            with self._state(write=True) as state:
                job = self._job(state, run.schedule_id)
                row = next(row for row in job["history"] if row["due"] == run.due and row["status"] == "running")
                row.update(status=outcome, detail=detail)
                if outcome == "blocked" and job["state"] != "cancelled":
                    job["state"] = "blocked"
            return run.occurrence_id
