"""Explicit, per-folder notes. A new conversation sees a small selection once."""
from __future__ import annotations

import json
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from freehand.runtime import auth


def scope(cwd: Path) -> str:
    folder = cwd.resolve()
    if folder.parent == (auth.home() / "workspaces").resolve():
        return "@no-project"
    return os.path.normcase(str(folder))


def database():
    db = sqlite3.connect(auth.home() / "memory.sqlite3", timeout=5)
    db.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, "
               "scope TEXT NOT NULL, body TEXT NOT NULL, UNIQUE(scope, body))")
    return db


def command(cwd: Path, name: str, args: str) -> str:
    here = scope(cwd)
    with closing(database()) as db, db:
        if name == "remember":
            target = here
            if args.split(maxsplit=1)[:1] == ["--global"]:
                target, args = "*", args[len("--global"):].strip()
            if not args or len(args) > 800:
                return "Use /remember [--global] texto (até 800 caracteres)."
            db.execute("INSERT OR IGNORE INTO notes(scope,body) VALUES (?,?)", (target, args))
            key = db.execute("SELECT id FROM notes WHERE scope=? AND body=?", (target, args)).fetchone()[0]
            label = "global" if target == "*" else "desta pasta"
            return f"Memória {label} #{key} salva. Disponível nas próximas conversas."
        if name == "forget":
            if not re.fullmatch(r"#?[0-9]{1,18}", args):
                return "Use /forget número. Consulte /memory para ver os números."
            key = int(args.lstrip("#"))
            deleted = db.execute("DELETE FROM notes WHERE id=? AND scope IN (?, '*')", (key, here))
            return f"Memória #{key} removida." if deleted.rowcount else "Memória não encontrada."
        rows = db.execute("SELECT id, scope, body FROM notes WHERE scope IN (?, '*') ORDER BY id DESC", (here,))
        notes = [f"#{i} · {'global' if s == '*' else 'pasta'} · {body}"
                 for i, s, body in rows if args.casefold() in body.casefold()]
        return "\n\n".join(notes[:50]) or "Nenhuma memória encontrada. Use /remember para salvar."


def recall(cwd: Path, request: str) -> str:
    if not (auth.home() / "memory.sqlite3").is_file():
        return ""
    words = set(re.findall(r"\w{4,}", request.casefold()))
    with closing(database()) as db:
        rows = db.execute("SELECT id, body FROM notes WHERE scope IN (?, '*') ORDER BY id DESC LIMIT 200",
                          (scope(cwd),)).fetchall()
    rows.sort(key=lambda row: len(words.intersection(re.findall(r"\w+", row[1].casefold()))), reverse=True)
    selected = []
    for i, body in rows[:5]:
        note = json.dumps({"id": i, "note": body}, ensure_ascii=False).replace("<", "\\u003c")
        if sum(map(len, selected)) + len(note) <= 1800:
            selected.append(note)
    if not selected:
        return ""
    return "<saved_notes>\n" + "\n".join(selected) + "\n</saved_notes>\n"
