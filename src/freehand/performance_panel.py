"""Content-free model timings from a session journal shared across interfaces."""
from __future__ import annotations

import json
import math
import os
import stat
from collections import deque
from pathlib import Path

_MAX_BYTES = 512 * 1024
_MAX_CALLS = 30


def _check_path(path: Path, predicate) -> os.stat_result:
    info = path.lstat()
    if not predicate(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError("unexpected journal path type")
    return info


def _read_tail(session_dir: Path) -> tuple[bytes, bool]:
    root = session_dir.resolve(strict=True)
    log = root / "log"
    journal = log / "journal.jsonl"
    log_info = _check_path(log, stat.S_ISDIR)
    expected = _check_path(journal, stat.S_ISREG)
    if expected.st_nlink != 1:
        raise ValueError("unexpected journal link count")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(journal, flags), "rb") as stream:
        actual = os.fstat(stream.fileno())
        if (not stat.S_ISREG(actual.st_mode) or actual.st_nlink != 1 or not os.path.samestat(expected, actual)
                or not os.path.samestat(log_info, _check_path(log, stat.S_ISDIR)) or journal.resolve() != journal):
            raise ValueError("journal changed while opening")
        start = max(0, actual.st_size - _MAX_BYTES)
        stream.seek(start)
        data = stream.read(actual.st_size - start)
    partial = bool(start or len(data) != actual.st_size - start)
    if start:
        data = data.partition(b"\n")[2]
    if data and not data.endswith(b"\n"):
        # The writer may be appending this line. Retry at the next refresh.
        data = data.rpartition(b"\n")[0]
        partial = True
    return data, partial


def _duration_ms(value: object) -> int | None:
    # Zero is also used when the runtime has no latency. Only report positive, safe numbers.
    if type(value) not in (int, float) or not 0.05 <= value < 9_000_000_000_000 or not math.isfinite(value):
        return None
    return (round(value * 10) * 100) or None


def read_journal_timings(session_dir: Path) -> dict:
    """Read an already authorized session directory. Never return identifiers or journal content."""
    try:
        data, partial = _read_tail(Path(session_dir))
    except (OSError, ValueError, RuntimeError):
        return {"status": "unavailable", "partial": False, "modelCalls": []}

    calls: deque[dict] = deque(maxlen=_MAX_CALLS)
    for line in data.split(b"\n"):
        if not line.strip():
            continue
        try:
            row = json.loads(line.decode("utf-8"))
        except (ValueError, RecursionError):
            partial = True
            continue
        if not isinstance(row, dict):
            partial = True
            continue
        if row.get("kind") != "model_call":
            continue
        purpose = row.get("purpose")
        if purpose not in (None, "compaction"):
            continue  # Do not mix title generation, schedules, or agent tasks into these measures.
        if len(calls) == _MAX_CALLS:
            partial = True
        calls.append({"purpose": "compaction" if purpose == "compaction" else "response",
                      "durationMs": _duration_ms(row.get("latency_s"))})
    return {"status": "ok", "partial": partial, "modelCalls": list(calls)}
