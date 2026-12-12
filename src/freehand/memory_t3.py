"""Read T3's v2 projection and legacy projection without opening T3 for writing."""
from __future__ import annotations

import os
import sqlite3
import time
from contextlib import closing
from functools import lru_cache
from pathlib import Path

_V2 = ("orchestration_v2_projection_messages", "orchestration_v2_projection_threads")
_V1 = ("projection_thread_messages", "projection_threads")
_ROLES = "m.role IN ('user', 'assistant')"
_MAX_MESSAGE = 256 * 1024
_SCAN_ROWS = 5000
_SCAN_CHARS = 24 * 1024 * 1024


def _paths() -> list[Path]:
    override = os.environ.get("FREEHAND_T3_HISTORY_DB")
    if override:
        path = Path(override)
        return [path] if path.is_absolute() else []
    root = Path.home() / ".t3" / "userdata"
    return [root / "statev2.sqlite", root / "state.sqlite"]


def _columns(db, table: str) -> set[str]:
    return {row[1] for row in db.execute(f"PRAGMA table_info({table})")}


def _layout(db, tables: set, pair: tuple[str, str], project: str | None, exclude_v2: bool):
    mt, tt = pair
    if not set(pair).issubset(tables):
        return None
    v2 = pair == _V2
    content, title = ("payload_json", "payload_json") if v2 else ("text", "title")
    if not {"thread_id", "message_id", "role", "created_at", content}.issubset(_columns(db, mt)):
        return None
    columns = _columns(db, tt)
    if not {"thread_id", "deleted_at", title}.issubset(columns):
        return None
    if v2:
        title_expr = "CASE WHEN json_valid(t.payload_json) THEN json_extract(t.payload_json, '$.title') END"
        body_expr = "CASE WHEN json_valid(m.payload_json) THEN json_extract(m.payload_json, '$.text') END"
    else:
        title_expr, body_expr = "t.title", "m.text"
    source = f"{mt} m JOIN {tt} t ON t.thread_id=m.thread_id"
    conditions = ["t.deleted_at IS NULL", _ROLES]
    args = []
    if project is not None:
        if "projection_projects" not in tables or "project_id" not in columns:
            return None
        project_columns = _columns(db, "projection_projects")
        if not {"project_id", "workspace_root"}.issubset(project_columns):
            return None
        source += " JOIN projection_projects p ON p.project_id=t.project_id"
        conditions.append("memory_same_project(p.workspace_root, ?) = 1")
        if "deleted_at" in project_columns:
            conditions.append("p.deleted_at IS NULL")
        args.append(project)
    if exclude_v2:
        conditions.append(f"NOT EXISTS (SELECT 1 FROM {_V2[1]} v WHERE v.thread_id=t.thread_id)")
    where = " AND ".join(conditions)
    sql = (f"SELECT substr(m.thread_id,1,160), m.role, substr({title_expr},1,160), "
           f"substr({body_expr},1,{_MAX_MESSAGE + 1}) FROM {source} WHERE {where} "
           "ORDER BY m.created_at DESC,m.message_id DESC LIMIT ?")
    return sql, args


def _read(path: Path, project: str | None, excerpt, limit: int) -> tuple[list[dict], str]:
    results = []
    deadline = time.monotonic() + 3
    partial = False
    try:
        wal = path.with_name(path.name + "-wal")
        partial = wal.exists() and wal.stat().st_size > 32
        uri = path.absolute().as_uri()
        if not uri.startswith("file:///"):  # SQLite's Windows URI handler requires an empty authority for UNC shares.
            uri = "file:////" + uri.removeprefix("file://")
        with closing(sqlite3.connect(uri + "?mode=ro&immutable=1", uri=True, timeout=0)) as db:
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("PRAGMA temp_store=MEMORY")
            db.set_progress_handler(lambda: time.monotonic() >= deadline, 5000)
            from freehand.memory_history import project_key

            key = lru_cache(maxsize=1024)(project_key)
            db.create_function("memory_same_project", 2, lambda folder, wanted: key(folder) == wanted,
                               deterministic=True)
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            v2 = _layout(db, tables, _V2, project, False)
            v1 = _layout(db, tables, _V1, project, _V2[1] in tables and "thread_id" in _columns(db, _V2[1]))
            if not (v1 or v2):
                return [], "unsupported"
            scanned = chars = 0
            for sql, args in filter(None, (v2, v1)):
                for sid, role, title, body in db.execute(sql, (*args, _SCAN_ROWS + 1)):
                    scanned += 1
                    if scanned > _SCAN_ROWS or time.monotonic() >= deadline or len(results) >= limit:
                        return results, "partial"
                    if isinstance(sid, str) and isinstance(body, str):
                        chars += len(body)
                        if chars > _SCAN_CHARS:
                            return results, "partial"
                        partial |= len(body) > _MAX_MESSAGE
                        match = excerpt(body[:_MAX_MESSAGE])
                        if match:
                            results.append({"source": "t3", "session": sid,
                                            "title": title if isinstance(title, str) and title else "T3 conversation",
                                            "role": role, "excerpt": match})
    except (OSError, ValueError, sqlite3.Error):
        return results, "partial" if results or time.monotonic() >= deadline else "unavailable"
    return results, "partial" if partial else "searched"


def search(project: str | None, excerpt, limit: int) -> tuple[list[dict], str]:
    status = "missing"
    for path in _paths():
        if path.is_file():
            results, status = _read(path, project, excerpt, limit)
            if status != "unsupported":
                return results, status
    return [], status
