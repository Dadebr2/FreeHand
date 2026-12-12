"""Read model-call accounting from local journals without depending on Insights."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from itertools import islice
import json
import os
from pathlib import Path

from freehand import session
from freehand.model_lab_transport import token_count
from freehand.runtime import auth

SCAN_SESSIONS = 120
SCAN_ENTRIES = 3000
JOURNAL_TAIL = 256 * 1024
TOKEN_FIELDS = ("input_tokens", "output_tokens", "cached_tokens", "cache_write_tokens", "reasoning_tokens")


def _tail(path: Path) -> tuple[list[tuple[str, dict]], bool]:
    try:
        if path.is_symlink() or path.parent.is_symlink():
            return [], True
        with path.open("rb") as f:
            size = f.seek(0, os.SEEK_END)
            start = max(0, size - JOURNAL_TAIL)
            f.seek(start)
            raw = f.read(JOURNAL_TAIL)
    except FileNotFoundError:
        return [], False
    except OSError:
        return [], True
    lines = raw.split(b"\n")
    # A writer may still be appending the last line and the first line may begin before the tail.
    records = []
    for line in lines[bool(start):-1]:
        if b'"model_call"' not in line:
            continue
        try:
            row = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if isinstance(row, dict) and row.get("kind") == "model_call":
            records.append((sha256(line.strip()).hexdigest(), row))
    return records, bool(start or lines[-1])


def _label(value: object) -> str | None:
    return value[:512] if isinstance(value, str) and value and not any(
        ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in value[:512]) else None


def _context(row: dict) -> dict:
    measured = token_count(row.get("context_tokens"))
    if "context_tokens" not in row:
        # Old journals recorded zero for both an unreported count and a measured zero.
        measured = token_count(row.get("input_tokens")) or None
    return {"input_tokens": measured, "limit_tokens": token_count(row.get("context_window")) or None,
            "model": _label(row.get("model")) or _label(row.get("request_model")),
            "source": "provider" if measured is not None else "unreported"}


def usage(cwd: Path, *, journal: Path | None = None) -> dict:
    """Project-only totals over bounded journal tails; the optional journal is selected by the host for the session."""
    project = os.path.normcase(str(cwd.resolve()))
    model_rows: dict[tuple, dict] = {}
    seen: set[tuple] = set()
    sources = 0
    root = auth.home() / "sessions"
    try:
        directories = list(islice(root.iterdir(), SCAN_ENTRIES + 1)) if not root.is_symlink() else []
        partial = len(directories) > SCAN_ENTRIES or root.is_symlink()
    except FileNotFoundError:
        directories, partial = [], False
    except OSError:
        directories, partial = [], True
    for d in sorted(directories[:SCAN_ENTRIES], reverse=True):
        try:
            metadata = d / "session.json"
            if d.is_symlink() or metadata.is_symlink() or not metadata.is_file():
                continue
            with metadata.open("rb") as source:
                info = json.loads(source.read(64 * 1024))
            raw = session.project_path(info) if isinstance(info, dict) else None
            if not isinstance(raw, str) or os.path.normcase(str(Path(raw).resolve())) != project:
                continue
        except (OSError, ValueError, RuntimeError):
            partial = True
            continue
        if sources == SCAN_SESSIONS:
            partial = True
            break
        sources += 1
        rows, clipped = _tail(d / "log" / "journal.jsonl")
        partial |= clipped
        occurrences: Counter[str] = Counter()
        for digest, row in rows:
            # Forks copy earlier records. An ordinal preserves repeated calls within a single old journal.
            occurrences[digest] += 1
            call_id = _label(row.get("model_call_id"))
            key = ("id", call_id) if call_id else (digest, occurrences[digest])
            model = _label(row.get("model")) or _label(row.get("request_model"))
            if key in seen or model is None:
                continue
            seen.add(key)
            connection, provider = _label(row.get("connection_id")), _label(row.get("provider"))
            group = (connection, provider, model)
            if group not in model_rows and len(model_rows) == 500:
                partial = True
                continue
            record = model_rows.setdefault(group, {"connection": connection, "provider": provider, "model": model,
                                                   "calls": 0, **dict.fromkeys(TOKEN_FIELDS), "measured_calls": 0})
            record["calls"] += 1
            context = _context(row)["input_tokens"]
            record["measured_calls"] += context is not None
            for field in TOKEN_FIELDS:
                value = token_count(row.get(field))
                if context is None and value == 0:
                    continue
                if value is not None:
                    record[field] = (record[field] or 0) + value
    context = None
    if journal is not None:
        rows, clipped = _tail(journal)
        partial |= clipped
        detached = ("compaction", "research", "objective_goal", "objective_review")
        latest = next((row for _, row in reversed(rows) if row.get("purpose") not in detached), None)
        if latest is not None:
            context = _context(latest)
    return {"models": sorted(model_rows.values(), key=lambda item: (-item["calls"], item["model"])),
            "context": context, "partial": partial, "sessions_scanned": sources}
