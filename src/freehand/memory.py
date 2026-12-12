"""Local notes, explicit learning proposals, and the Memory Center API."""
from __future__ import annotations

import json
import os
import re
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from freehand import memory_history, memory_learning, memory_ranking
from freehand.runtime import auth

MAX_RECALL = 1800
_DEFAULTS = {"mode": "manual", "budget": MAX_RECALL, "learning": False, "embeddings": False}
_NOTE_HELP = "Use /remember [--global|--project|--session] texto (até 800 caracteres)."
_SETTINGS_CONFLICT = "Memory settings changed or this panel is outdated. Reload settings and review before saving."


def scope(cwd: Path) -> str:
    folder = cwd.resolve()
    if folder.parent == (auth.home() / "workspaces").resolve():
        return "@no-project"
    return os.path.normcase(str(folder))


@dataclass(frozen=True)
class _Context:
    project: str | None
    sid: str | None
    legacy: str | None

    @property
    def keys(self) -> tuple[str, ...]:
        return tuple(key for key in dict.fromkeys(("*", self.project, self.legacy, self.session)) if key is not None)

    @property
    def session(self) -> str | None:
        return "@session:" + self.sid if self.sid else None

    @property
    def owner(self) -> tuple[str, str]:
        return os.path.normcase(str(auth.home().resolve())), self.sid or ""

    def kind(self, key: str) -> str:
        return "user" if key == "*" else "session" if key == self.session else "project"

    def target(self, selected: str) -> str:
        key = {"user": "*", "project": self.project, "session": self.session}.get(selected)
        if key is None:
            raise ValueError("That scope is unavailable in this conversation.")
        return key


def _context(cwd: Path, session_dir: Path | None) -> _Context:
    current = scope(cwd)
    if session_dir is None:
        return _Context(None if current == "@no-project" else current, None, None)
    meta = memory_history.metadata(session_dir)
    project = meta.get("project", None if current == "@no-project" else meta.get("cwd", str(cwd)))
    canonical = memory_history.project_key(project, resolve=True)
    if not canonical:
        return _Context(None, session_dir.name, None)
    legacy = current if current not in (canonical, "@no-project") else None
    return _Context(canonical, session_dir.name, legacy)


def _path() -> Path:
    return auth.home() / "memory.sqlite3"


def database():
    db = sqlite3.connect(_path(), timeout=5)
    try:
        db.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                   "scope TEXT NOT NULL, body TEXT NOT NULL, UNIQUE(scope, body))")
        db.execute("CREATE TABLE IF NOT EXISTS memory_settings (name TEXT PRIMARY KEY, value TEXT NOT NULL)")
    except sqlite3.Error:
        db.close()
        raise
    return db


@contextmanager
def _store(*, write: bool = False):
    if not write and not _path().is_file():
        yield None
        return
    with closing(database()) as db, db:
        if write:
            db.execute("BEGIN IMMEDIATE")
        yield db


def _settings(db) -> tuple[dict, str, str]:
    result = _DEFAULTS.copy()
    revision, epoch = "0", ""
    if db is not None:
        for key, value in db.execute("SELECT name,value FROM memory_settings"):
            if key == "revision":
                revision = value
            elif key == "learning_epoch":
                epoch = value
            elif key in result:
                try:
                    result[key] = _setting(key, json.loads(value))
                except ValueError:
                    pass
    return result, revision, epoch


def _setting(key: str, value):
    if key == "mode" and value in ("auto", "manual", "off"):
        return value
    if key == "budget" and type(value) is int and 0 <= value <= MAX_RECALL:
        return value
    if key in ("learning", "embeddings") and type(value) is bool:
        return value
    raise ValueError(f"Invalid memory setting: {key}.")


def _text(value, limit: int, *, empty: bool = False) -> str:
    if isinstance(value, str) and len(value) <= limit and "\0" not in value:
        value = value.strip()
        if (value or empty) and all(not 0xD800 <= ord(ch) <= 0xDFFF for ch in value):
            return value
    raise ValueError(f"Enter {'up to' if empty else '1 to'} {limit} characters of text.")


def _id(value) -> int:
    if type(value) is int:
        value = str(value)
    if isinstance(value, str) and re.fullmatch(r"#?[0-9]{1,19}", value):
        key = int(value.lstrip("#"))
        if 0 < key <= 2**63 - 1:
            return key
    raise ValueError("Invalid note number.")


def _rows(db, keys: tuple[str, ...], *, query: str = "", before: int | None = None, limit: int = 200) -> list:
    if db is None or not keys:
        return []
    placeholders = ",".join("?" for _ in keys)
    clauses, args = [f"scope IN ({placeholders})"], list(keys)
    if before is not None:
        clauses.append("id < ?")
        args.append(before)
    if query:
        db.create_function("memory_normalize", 1, memory_ranking.normalize, deterministic=True)
        clauses.append("instr(memory_normalize(body), ?) > 0")
        args.append(memory_ranking.normalize(query))
    where = " AND ".join(clauses)
    return db.execute(f"SELECT id,scope,body FROM notes WHERE {where} ORDER BY id DESC LIMIT ?",
                      (*args, limit)).fetchall()


def _insert(db, key: str, body: str) -> int:
    db.execute("INSERT OR IGNORE INTO notes(scope,body) VALUES (?,?)", (key, body))
    return db.execute("SELECT id FROM notes WHERE scope=? AND body=?", (key, body)).fetchone()[0]


def command(cwd: Path, name: str, args: str, *, session_dir: Path | None = None) -> str:
    ctx = _context(cwd, session_dir)
    args = args.strip()
    keys = ctx.keys
    parts = args.split(maxsplit=1)
    if name in ("memory", "forget") and parts[:1] == ["--legacy"]:
        if not ctx.sid or ctx.project:
            return "Use --legacy apenas em uma conversa sem projeto."
        keys, args = ("@no-project",), parts[1] if len(parts) > 1 else ""
    if name == "remember":
        flags = {"--global": "user", "--user": "user", "--project": "project", "--session": "session"}
        target = "project" if ctx.project else "session"
        if parts and parts[0] in flags:
            target, args = flags[parts[0]], parts[1] if len(parts) > 1 else ""
        try:
            body = _text(args, 800)
            key = ctx.target(target)
        except ValueError:
            return _NOTE_HELP
        with _store(write=True) as db:
            note_id = _insert(db, key, body)
        label = {"user": "global", "project": "desta pasta", "session": "desta conversa"}[target]
        return f"Memória {label} #{note_id} salva."
    if name == "forget":
        try:
            note_id = _id(args)
        except ValueError:
            return "Use /forget número. Consulte /memory para ver os números."
        if not _path().is_file():
            return "Memória não encontrada."
        with _store(write=True) as db:
            deleted = False
            row = db.execute("SELECT scope FROM notes WHERE id=?", (note_id,)).fetchone()
            if row and row[0] in keys:
                deleted = bool(db.execute("DELETE FROM notes WHERE id=?", (note_id,)).rowcount)
        return f"Memória #{note_id} removida." if deleted else "Memória não encontrada."
    with _store() as db:
        rows = _rows(db, keys, query=args, limit=50)
    labels = {"user": "global", "project": "pasta", "session": "conversa"}
    return "\n\n".join(f"#{i} · {labels[ctx.kind(key)]} · {body}" for i, key, body in rows) or (
        "Nenhuma memória encontrada. Use /remember para salvar.")


def _embedding_path() -> Path:
    return auth.home() / "memory-embeddings.txt"


def _recall(db, ctx: _Context, request: str, *, manual: bool) -> str:
    settings, _, _ = _settings(db)
    if settings["mode"] == "off" or (settings["mode"] == "manual" and not manual) or not settings["budget"]:
        return ""
    rows = _rows(db, ctx.keys)
    if not rows:
        return ""
    path = _embedding_path() if settings["embeddings"] else None
    prefix, suffix = "<saved_notes>\n", "</saved_notes>\n"
    selected = []
    size = len(prefix) + len(suffix)
    for i, _, body in memory_ranking.rank(rows, request[:8000], path):
        note = json.dumps({"id": i, "note": body}, ensure_ascii=False).replace("<", "\\u003c") + "\n"
        if size + len(note) <= settings["budget"]:
            selected.append(note)
            size += len(note)
            if len(selected) == 5:
                break
    return prefix + "".join(selected) + suffix if selected else ""


def recall(cwd: Path, request: str, *, session_dir: Path | None = None, manual: bool = False) -> str:
    try:
        with _store() as db:
            return "" if db is None else _recall(db, _context(cwd, session_dir), request, manual=manual)
    except (OSError, sqlite3.Error):
        return ""  # A damaged or unavailable memory must never block the conversation.


def propose(cwd: Path, session_dir: Path, user_text: str) -> bool:
    """Call with admitted, raw user text only. The runtime never writes or recalls proposals."""
    try:
        with _store() as db:
            settings, _, epoch = _settings(db)
            if settings["learning"] and settings["mode"] != "off":
                return memory_learning.offer((*_context(cwd, session_dir).owner, epoch), user_text)
    except (OSError, sqlite3.Error):
        pass
    return False


def _public_note(ctx: _Context, row: tuple) -> dict:
    i, key, body = row
    return {"id": str(i), "scope": ctx.kind(key), "body": body}


def _update(db, ctx: _Context, data: dict, *, delete: bool) -> dict:
    note_id = _id(data.get("id"))
    row = db.execute("SELECT scope,body FROM notes WHERE id=?", (note_id,)).fetchone()
    if not row or row[0] not in ctx.keys:
        raise ValueError("Note not found in this conversation's scopes.")
    key, original = row
    if ("expected_body" in data and original != data["expected_body"] or
            "expected_scope" in data and ctx.kind(key) != data["expected_scope"]):
        raise ValueError("This note changed. Refresh the list and try again.")
    if delete:
        db.execute("DELETE FROM notes WHERE id=?", (note_id,))
        return {"id": str(note_id)}
    selected = data.get("scope", ctx.kind(key))
    if not isinstance(selected, str):
        raise ValueError("Invalid memory scope.")
    new_key = key if selected == ctx.kind(key) else ctx.target(selected)
    body = _text(data.get("body"), 800)
    try:
        db.execute("UPDATE notes SET scope=?,body=? WHERE id=?", (new_key, body, note_id))
    except sqlite3.IntegrityError:
        raise ValueError("An identical note already exists in that scope.") from None
    return {"note": _public_note(ctx, (note_id, new_key, body))}


def _handle(ctx: _Context, session_dir: Path, data: dict) -> dict:
    action = data.get("action")
    if not isinstance(action, str):
        raise ValueError("Memory action is required.")
    if action == "history":
        query = _text(data.get("query"), 300)
        selected = data.get("scope", "project" if ctx.project else "session")
        if selected not in ("user", "project", "session") or selected == "project" and not ctx.project:
            raise ValueError("Invalid history scope.")
        include_t3 = data.get("t3", False)
        if type(include_t3) is not bool or include_t3 and selected == "session":
            raise ValueError("T3 is available only for project and user history.")
        return memory_history.search(session_dir, ctx.project, query, selected, include_t3=include_t3)
    if action in ("overview", "list", "retrieve"):
        with _store() as db:
            if action == "retrieve":
                return {"context": _recall(db, ctx, _text(data.get("query"), 300), manual=True)}
            settings, revision, epoch = _settings(db)
            selected = data.get("scope", "all")
            if selected not in ("all", "user", "project", "session"):
                raise ValueError("Invalid memory scope.")
            keys = tuple(key for key in ctx.keys if selected in ("all", ctx.kind(key)))
            rows = _rows(db, keys, query=_text(data.get("query", ""), 300, empty=True),
                         before=_id(data["before"]) if data.get("before") is not None else None, limit=51)
            enabled = settings["learning"] and settings["mode"] != "off"
            return {"notes": [_public_note(ctx, row) for row in rows[:50]],
                    "before": str(rows[49][0]) if len(rows) > 50 else None,
                    "settings": settings, "settings_revision": revision, "project": ctx.project is not None,
                    "embedding_file": settings["embeddings"] and memory_ranking.embedding_status(_embedding_path()),
                    "proposals": memory_learning.list_for((*ctx.owner, epoch)) if enabled else []}
    if action not in ("save", "delete", "settings", "confirm", "dismiss"):
        raise ValueError("Unknown memory action.")
    clear_proposals = False
    with _store(write=True) as db:
        if action == "settings":
            settings, revision, _ = _settings(db)
            if data.get("settings_revision") != revision:
                raise ValueError(_SETTINGS_CONFLICT)
            changes = data.get("settings")
            if not isinstance(changes, dict) or not changes or changes.keys() - _DEFAULTS.keys():
                raise ValueError("Invalid memory settings.")
            validated = {name: _setting(name, value) for name, value in changes.items()}
            changes = {name: value for name, value in validated.items() if value != settings[name]}
            if changes:
                revision = uuid4().hex
                updates = [(name, json.dumps(value)) for name, value in changes.items()]
                db.executemany("INSERT OR REPLACE INTO memory_settings(name,value) VALUES (?,?)",
                               [*updates, ("revision", revision)])
                settings.update(changes)
            clear_proposals = changes.get("learning") is False or changes.get("mode") == "off"
            if clear_proposals:
                db.execute("INSERT OR REPLACE INTO memory_settings(name,value) VALUES ('learning_epoch',?)",
                           (uuid4().hex,))
            result = {"settings": settings, "settings_revision": revision}
        elif action in ("confirm", "dismiss"):
            settings, _, epoch = _settings(db)
            pid = data.get("proposal")
            owner = (*ctx.owner, epoch)
            proposal = next((p for p in memory_learning.list_for(owner) if p["id"] == pid), None)
            if not settings["learning"] or settings["mode"] == "off" or proposal is None:
                raise ValueError("This learning proposal has expired or is unavailable.")
            result = {"proposal": pid}
            if action == "confirm":
                selected = data.get("scope", "project" if ctx.project else "session")
                if not isinstance(selected, str):
                    raise ValueError("Invalid memory scope.")
                body = _text(data.get("body", proposal["body"]), 800)
                key = ctx.target(selected)
                result["note"] = _public_note(ctx, (_insert(db, key, body), key, body))
        elif action == "delete" or data.get("id") is not None:
            result = _update(db, ctx, data, delete=action == "delete")
        else:
            selected = data.get("scope", "project" if ctx.project else "session")
            if not isinstance(selected, str):
                raise ValueError("Invalid memory scope.")
            key = ctx.target(selected)
            body = _text(data.get("body"), 800)
            result = {"note": _public_note(ctx, (_insert(db, key, body), key, body))}
    if action in ("confirm", "dismiss"):
        memory_learning.remove(owner, result["proposal"])
    elif clear_proposals:
        memory_learning.clear(ctx.owner[0])
    return result


def handle(ctl, data) -> dict:
    """Handle one authenticated, same-origin Memory Center request for the resolved controller."""
    if not isinstance(data, dict):
        raise ValueError("Expected a memory request object.")
    try:
        return _handle(_context(ctl.cwd, ctl.dir), ctl.dir, data)
    except (OSError, sqlite3.Error):
        raise ValueError("Local memory is unavailable. Check the Freehand profile and try again.") from None
