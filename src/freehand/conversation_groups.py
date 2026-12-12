"""Desktop groups. Only references live here. No text is added to a session by this module."""
from __future__ import annotations

import hashlib
import json
import re
import time
import uuid

from freehand import export, session, workbench_state
from freehand.workbench import require


def label(value, size=100):
    require(isinstance(value, str) and 0 < len(value.strip()) <= size, f"Use de 1 a {size} caracteres.")
    return value.strip()


def lookup(sid):
    require(isinstance(sid, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", sid), "Sessão inválida.")
    directory = session.sessions_dir() / sid
    if directory.is_symlink() or directory.resolve().parent != session.sessions_dir().resolve():
        return {}
    info = session.info(directory)
    return info if info.get("interactive") and info.get("id") == sid else {}


def identity(info):
    return [info.get("created"), info.get("cwd"), session.project_path(info)]


def last_reply(info):
    reply = None
    for event in export.timeline(info["path"]):
        if event.get("kind") == "user":
            reply = None
        elif event.get("kind") == "assistant" and event.get("text"):
            reply = event
    if not reply:
        return None, ""
    text = reply["text"]
    stamp = str(reply.get("ts")) + "\n" + text
    return hashlib.sha256(stamp.encode()).hexdigest(), text


def member(group, sid):
    require(isinstance(sid, str) and sid in group["members"], "Sessão fora do grupo.")
    return group["members"][sid]


def current(group, sid):
    record = member(group, sid)
    info = lookup(sid)
    require(info and record["identity"] == identity(info), "Sessão indisponível ou alterada.", 409)
    return info


def transfer(group, source, target):
    origin = current(group, source)
    dest = current(group, target)
    project = session.project_path(origin)
    require(source != target and project and project == session.project_path(dest),
            "Escolha duas sessões diferentes do mesmo projeto.")
    return origin


def details(group, hub):
    rows = []
    for sid, record in group["members"].items():
        info = lookup(sid)
        row = {"id": sid, "title": "Sessão indisponível", "missing": True}
        if info and record["identity"] == identity(info):
            row = {**hub.row(info), "folder": session.project_path(info)}
        rows.append({**row, "task": record["task"], "needs": record["needs"], "status": record["status"]})
    return {"id": group["id"], "name": group["name"], "members": rows,
            "lead": group["lead"], "deliveries": group["deliveries"]}


def operate(groups, data):
    action = data.get("action")
    if action == "create":
        group = dict(id=uuid.uuid4().hex, name=label(data.get("name")), members={}, lead=None, deliveries=[])
        groups.append(group)
        if not data.get("sid"):
            return
        action = "add"
    else:
        group = next((g for g in groups if g["id"] == data.get("id")), None)
        require(group, "Grupo não encontrado.", 404)
    sid = data.get("sid")
    members = group["members"]
    if action == "rename":
        group["name"] = label(data.get("name"))
    elif action == "delete":
        groups.remove(group)
    elif action == "add":
        info = lookup(sid)
        require(info, "Sessão indisponível.")
        require(sid not in members, "A sessão já pertence a este grupo.")
        members[sid] = dict(identity=identity(info), task="", needs=None, status="open")
        group["lead"] = group["lead"] or sid
    elif action == "remove":
        member(group, sid)
        del members[sid]
        if group["lead"] == sid:
            group["lead"] = next(iter(members), None)
        for item in members.values():
            if item["needs"] == sid:
                item.update(needs=None, status="waiting")
        group["deliveries"] = [d for d in group["deliveries"] if sid not in (d["source"], d["target"])]
    elif action == "lead":
        current(group, sid)
        group["lead"] = sid
    elif action == "assign":
        current(group, sid)
        status = data.get("status")
        require(status in ("waiting", "done", "open", "blocked"), "Estado inválido.")
        needs = data.get("needs") or None
        node = needs
        while node:
            require(node != sid, "A tarefa não pode depender de si mesma, nem indiretamente.")
            node = member(group, node)["needs"]
        task = data.get("task")
        require(isinstance(task, str) and len(task) <= 2000, "Tarefa inválida.")
        members[sid].update(task=task.strip(), needs=needs, status=status)
    elif action in ("source", "publish"):
        target = data.get("target")
        origin = transfer(group, sid, target)
        digest, text = last_reply(origin)
        require(digest, "Não há resposta disponível para publicar.")
        if action == "source":
            return {"text": text, "ref": digest}
        require(data.get("ref") == digest, "A resposta mudou. Abra a prévia novamente.", 409)
        snippet = label(data.get("snippet"), 12000)
        start = text.find(snippet)
        require(start >= 0, "Escolha um trecho da resposta original.")
        for old in group["deliveries"]:
            if (old["source"], old["target"]) == (sid, target):
                old["superseded"] = True
        group["deliveries"].append(dict(id=uuid.uuid4().hex, ref=digest, source=sid, target=target,
                                        start=start, size=len(snippet), date=int(time.time())))
    elif action == "preview":
        selected = data.get("selected")
        require(isinstance(selected, list) and selected and all(isinstance(k, str) for k in selected)
                and len(set(selected)) == len(selected), "Selecione as entregas.")
        items = []
        for key in selected:
            item = next((d for d in group["deliveries"] if d["id"] == key and d["target"] == sid), None)
            require(item and not item.get("superseded"), "Entrega substituída ou removida.", 409)
            digest, text = last_reply(transfer(group, item["source"], sid))
            require(digest == item["ref"], "A resposta mudou. Publique uma entrega atualizada.", 409)
            start = item["start"]
            items.append(text[start:start + item["size"]])
        return {"items": items}
    else:
        raise ValueError("Ação desconhecida.")


def handle(hub, data):
    with workbench_state.connect() as db:
        db.execute("CREATE TABLE IF NOT EXISTS conversation_groups (id INTEGER PRIMARY KEY, rev INTEGER, data TEXT)")
        row = db.execute("SELECT rev, data FROM conversation_groups WHERE id=1").fetchone()
        revision, groups = (row[0], json.loads(row[1])) if row else (0, [])
        if data.get("action") != "list":
            require(data.get("revision") == revision, "Os grupos mudaram em outra janela. Reabra o painel.", 409)
            result = operate(groups, data)
            if result is not None:
                return result
            # Compare and swap, including two windows creating their first group.
            payload = json.dumps(groups)
            if row:
                changed = db.execute("UPDATE conversation_groups SET rev=rev+1, data=? WHERE id=1 AND rev=?",
                                     (payload, revision))
            else:
                changed = db.execute("INSERT OR IGNORE INTO conversation_groups VALUES (1, 1, ?)", (payload,))
            require(changed.rowcount == 1, "Os grupos mudaram. Reabra o painel.", 409)
            revision += 1
    return {"revision": revision, "groups": [details(g, hub) for g in groups]}
