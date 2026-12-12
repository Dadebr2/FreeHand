"""Keep explicit learning suggestions transient until the person accepts one."""
from __future__ import annotations

import re
import threading
import time
from collections import OrderedDict
from uuid import uuid4

_REQUEST = re.compile(
    r"^(?:(?:please\s+)?remember(?:\s+that(?:\s*:\s*|\s+)|\s*:\s*)"
    r"|lembre(?:-se\s+de)?\s+que(?:\s*:\s*|\s+)|lembre-se\s*:\s*)([^\r\n]+)\s*$", re.I,
)
_SENSITIVE = re.compile(
    r"\b(?:passwords?|passphrases?|secret\w*|credentials?|senha\w*|credencia\w*|segredo\w*|"
    r"tokens?|bearer|authorization|api[ _-]?keys?|access[ _-]?keys?|private[ _-]?keys?|"
    r"chave\s+(?:privada|de api|de acesso)|cpf|ssn|cvc|cvv)\b"
    r"|-----BEGIN |(?:https?|ssh|ftp)://|[\w.+-]+@[\w.-]+\.[a-z]{2,}"
    r"|\b[a-z\d_+/=\-]{20,}\b|(?:\d[ .()\-]*){8,}", re.I,
)
_Owner = tuple[str, str, str]
_PENDING: OrderedDict[_Owner, dict[str, tuple[float, str]]] = OrderedDict()
_LOCK = threading.Lock()
_TTL = 3600


def _expire(now: float) -> None:
    for key, rows in list(_PENDING.items()):
        for pid, (created, _) in list(rows.items()):
            if now - created >= _TTL:
                del rows[pid]
        if not rows:
            del _PENDING[key]


def offer(owner: _Owner, text: str) -> bool:
    if not isinstance(text, str) or len(text) > 860:
        return False
    text = text.strip()
    if "\n" in text or "\r" in text:
        return False
    match = _REQUEST.fullmatch(text)
    if not match:
        return False
    body = match[1].strip()
    if not 3 <= len(body) <= 800 or not all(ch.isprintable() for ch in body) or _SENSITIVE.search(body):
        return False
    now = time.monotonic()
    with _LOCK:
        _expire(now)
        rows = _PENDING.setdefault(owner, {})
        if any(value == body for _, value in rows.values()):
            return False
        _PENDING.move_to_end(owner)
        rows[uuid4().hex] = now, body
        if len(rows) > 8:
            del rows[next(iter(rows))]
        if len(_PENDING) > 128:
            _PENDING.popitem(last=False)
    return True


def list_for(owner: _Owner) -> list[dict]:
    with _LOCK:
        _expire(time.monotonic())
        return [{"id": pid, "body": body} for pid, (_, body) in reversed(_PENDING.get(owner, {}).items())]


def remove(owner: _Owner, pid: str) -> None:
    with _LOCK:
        rows = _PENDING.get(owner)
        if rows is not None:
            rows.pop(pid, None)
            if not rows:
                del _PENDING[owner]


def clear(profile: str) -> None:
    with _LOCK:
        for key in list(_PENDING):
            if key[0] == profile:
                del _PENDING[key]
