"""Scope-bound, read-only message search. No transcript index or model context is written."""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

from freehand import memory_t3
from freehand.memory_ranking import normalize, words
from freehand.runtime import auth

_MAX_FILES = 500
_FILE_BYTES = 12 * 1024 * 1024
_TOTAL_BYTES = 48 * 1024 * 1024
_MAX_RESULTS = 36


def _read(path: Path, limit: int):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("History file exceeds the search limit")
    return json.loads(raw)


def metadata(directory: Path) -> dict:
    try:
        meta = _read(directory / "session.json", 65536)
        return meta if isinstance(meta, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def project_key(value, *, resolve: bool = False) -> str | None:
    if isinstance(value, str) and value and "\0" not in value and Path(value).is_absolute():
        try:
            folder = Path(value).resolve() if resolve else Path(value)
            return os.path.normcase(os.path.normpath(str(folder)))
        except (OSError, ValueError, RuntimeError):
            pass
    return None


@dataclass(frozen=True)
class Query:
    terms: tuple[str, ...]

    def excerpt(self, text: str) -> str | None:
        normalized = normalize(text)
        positions = [normalized.find(term) for term in self.terms]
        if min(positions) < 0:
            return None
        start = max(0, min(positions) - 80)
        end = start + 280
        excerpt = " ".join(text[start:end].split())
        return ("…" if start else "") + excerpt + ("…" if end < len(text) else "")


def _conversation(item: dict) -> tuple[str, str] | None:
    role = item.get("role")
    if role not in ("user", "assistant"):
        return None
    content = item.get("content")
    if isinstance(content, list):
        content = "\n".join(part["text"] for part in content if isinstance(part, dict)
                            and part.get("type") in ("text", "input_text", "output_text")
                            and isinstance(part.get("text"), str))
    if not isinstance(content, str):
        return None
    if role == "user":
        if content.lstrip().startswith("<context>"):
            content = content.partition("</context>")[2]
        if content.lstrip().startswith("<saved_notes>"):
            content = content.partition("</saved_notes>")[2]
    return role, content


def _journal(path: Path, limit: int, deadline: float) -> list[tuple[str, str]] | None:
    entries: list[tuple[str, str]] = []
    turns: list[int] = []
    used, seen = 0, False
    with path.open("rb") as stream:
        while line := stream.readline(limit - used + 1):
            used += len(line)
            if used > limit or time.monotonic() >= deadline:
                raise ValueError("Conversation journal exceeds the search limit")
            row = json.loads(line)
            if not isinstance(row, dict):
                continue
            kind = row.get("kind")
            if kind == "rewind":
                keep = row.get("users")
                if type(keep) is not int or keep < 0:
                    raise ValueError("Invalid rewind marker")
                if keep < len(turns):
                    del entries[turns[keep]:]
                    del turns[keep:]
                seen = True
            elif kind in ("user", "assistant") and not row.get("context_only"):
                pair = _conversation({"role": kind, "content": row.get("text")})
                if pair:
                    seen = True
                    if kind == "user" and not row.get("queued"):
                        turns.append(len(entries))
                    entries.append(pair)
    return entries if seen else None


def _inputs(directory: Path) -> tuple[Path, Path]:
    return directory / "log" / "journal.jsonl", directory / "transcript.json"


def _transcript(path: Path, limit: int) -> tuple[list[tuple[str, str]], bool]:
    payload = _read(path, limit)
    items = payload.get("items") if isinstance(payload, dict) else payload
    if not isinstance(items, list):
        raise ValueError("Invalid transcript")
    pairs, omitted = [], False
    for item in items:
        if not isinstance(item, dict):
            continue
        # The provider transcript uses the same user role for shell context and human messages.
        if item.get("role") == "user":
            omitted = True
        elif pair := _conversation(item):
            pairs.append(pair)
    return pairs, omitted


def _candidates(directory: Path, project: str | None, scope: str, deadline: float):
    if scope == "session":
        return [directory], False
    root = auth.home() / "sessions"
    if not root.is_dir():
        return [], False
    allowed_root = root.resolve()
    selected = []
    partial = False
    for path in root.iterdir():
        if time.monotonic() >= deadline:
            partial = True
            break
        try:
            if not path.is_dir() or path.is_symlink() or path.resolve().parent != allowed_root:
                continue
            meta = metadata(path)
            if not meta:
                continue
            if scope == "project" and project_key(meta.get("project", meta.get("cwd"))) != project:
                continue
            for file in _inputs(path):
                try:
                    modified = file.stat().st_mtime
                except FileNotFoundError:
                    continue
                selected.append((modified, path))
                break
        except (OSError, ValueError, RuntimeError):
            continue
    return [path for _, path in sorted(selected, reverse=True)], partial


def _freehand(directory: Path, project: str | None, scope: str, query: Query) -> tuple[list[dict], bool]:
    results, partial, budget = [], False, _TOTAL_BYTES
    deadline = time.monotonic() + 5
    candidates, partial = _candidates(directory, project, scope, time.monotonic() + 2.5)
    partial = partial or len(candidates) > _MAX_FILES
    for path in candidates[:_MAX_FILES]:
        if time.monotonic() >= deadline:
            return results, True
        pairs = None
        for file in _inputs(path):
            try:
                size = file.stat().st_size
                if size > min(budget, _FILE_BYTES) or file.resolve() != path.resolve() / file.relative_to(path):
                    partial = True
                    continue
                budget -= size
                if file.name == "journal.jsonl":
                    pairs = _journal(file, size, deadline)
                else:
                    pairs, omitted = _transcript(file, size)
                    partial = partial or omitted
                if pairs is not None:
                    break
            except FileNotFoundError:
                continue
            except (OSError, ValueError, RecursionError, RuntimeError):
                partial = True
        if pairs is None:
            continue
        title = metadata(path).get("title")
        title = title[:160] if isinstance(title, str) and title else f"Conversation {path.name[:96]}"
        for role, text in reversed(pairs):
            if time.monotonic() >= deadline or len(results) == _MAX_RESULTS:
                return results, True
            excerpt = query.excerpt(text)
            if excerpt:
                results.append({"source": "freehand", "session": path.name, "title": title,
                                "role": role, "excerpt": excerpt})
    return results, partial


def search(directory: Path, project: str | None, text: str, scope: str, *, include_t3: bool) -> dict:
    terms = tuple(sorted(words(text)))
    if not terms or len(terms) > 20:
        raise ValueError("Search for 1 to 20 words.")
    query = Query(terms)
    if scope == "project":
        meta = metadata(directory)
        project = project_key(meta.get("project", meta.get("cwd"))) or project
    results, partial = _freehand(directory, project, scope, query)
    status = "disabled"
    if include_t3:
        matches, status = memory_t3.search(project if scope == "project" else None, query.excerpt, _MAX_RESULTS)
        results.extend(matches)
        partial = partial or status == "partial"
    return {"results": results, "partial": partial, "t3": status}
