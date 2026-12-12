"""Private skill editing and explicit, local Codex skill imports."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import threading
from contextlib import contextmanager
from pathlib import Path, PureWindowsPath
from uuid import uuid4

from freehand import session, usercommands
from freehand.runtime import auth, osutil

SKILL = "SKILL.md"
RECEIPT = ".freehand-extension.json"
SKILL_LIMIT = 192 * 1024
ASSET_LIMIT = 128 * 1024
TOTAL_LIMIT = 1024 * 1024
MAX_ENTRIES = 200
ASSET_DIRS = ("references", "assets")
ASSET_TYPES = {".md", ".txt", ".csv", ".tsv"}
COMPONENT = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_. -]{0,119}")
PRIVATE = re.compile(r"(?:^|[_. -])(auth|config|credentials?|hooks?|mcp|secrets?|settings|tokens?)(?:$|[_. -])", re.I)
INVOCATION = "disable-model-invocation"
RESERVED = {"archive", "branch", "clear", "context", "copy", "cost", "dashboard", "diff", "effort", "exit",
            "export", "extensions", "fork", "help", "login", "mcp", "model", "models", "new", "pin", "quit",
            "rename", "resume", "rewind", "settings", "skills", "teams", "undo", "lab", "actions"}
LOCK = threading.Lock()


class ExtensionError(ValueError):
    def __init__(self, status, en, pt):
        super().__init__(en)
        self.status, self.pt = status, pt


UNSAFE = (400, "Linked, special, or unsafe paths are not allowed.",
          "Caminhos vinculados, especiais ou inseguros não são permitidos.")
CONFLICT = (409, "This skill or command name is already in use.", "Esse nome de skill ou comando já está em uso.")
STALE = (409, "Something changed since the preview. Reload and review it again.",
         "Houve uma mudança desde a prévia. Recarregue e revise novamente.")
MISSING = (404, "The selected skill or local bundle could not be found.",
           "A skill ou o pacote local selecionado não foi encontrado.")
LIMIT = (413, "This skill or bundle exceeds the import limits.", "A skill ou o pacote excede os limites de importação.")
BAD_ATTACHMENTS = (400, "Select attachments using their relative paths and preview hashes.",
                   "Selecione os anexos usando seus caminhos relativos e os hashes da prévia.")
BAD_SKILL = (400, "Use UTF-8 Markdown with a name, a description, and instructions in the skill body.",
             "Use Markdown UTF-8 com nome, descrição e instruções no corpo da skill.")
DIVERGED = (409, "Local files differ from the last import. Sync will keep them as they are.",
            "Os arquivos locais diferem da última importação. A sincronização vai preservá-los.")
FILESYSTEM = (409, "Could not access the extension files. Check local permissions and try again.",
              "Não foi possível acessar os arquivos da extensão. Verifique as permissões locais e tente novamente.")


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _json(data):
    return json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode()


def _component(name):
    return COMPONENT.fullmatch(name) and not name.endswith((".", " ")) and not PureWindowsPath(name).is_reserved()


def _alias(value):
    if not isinstance(value, str) or not usercommands.NAME.fullmatch(value) or not _component(value):
        raise ExtensionError(400, "Use 1–40 lowercase letters, digits, underscores or hyphens for the name.",
                             "Use de 1 a 40 letras minúsculas, dígitos, sublinhados ou hífens para o nome.")
    return value


def _info(path, *, missing=False):
    """Check each component before following it, including Windows junctions."""
    for item in (*reversed(path.parents), path):
        try:
            info = item.lstat()
        except FileNotFoundError:
            if missing:
                return None
            raise ExtensionError(*MISSING) from None
        if (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or (item != path and not stat.S_ISDIR(info.st_mode))):
            raise ExtensionError(*UNSAFE)
    return info


def _directory(path, *, missing=False):
    info = _info(path, missing=missing)
    if info is not None and not stat.S_ISDIR(info.st_mode):
        raise ExtensionError(*UNSAFE)
    return info is not None


def _read(path, limit, *, missing=False):
    info = _info(path, missing=missing)
    if info is None:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
        raise ExtensionError(*UNSAFE)
    if info.st_size > limit:
        raise ExtensionError(*LIMIT)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as file:
        opened = os.fstat(file.fileno())
        current = _info(path)
        if (not stat.S_ISREG(opened.st_mode) or opened.st_nlink > 1 or not os.path.samestat(info, opened)
                or not os.path.samestat(current, opened)):
            raise ExtensionError(*UNSAFE)
        data = file.read(limit + 1)
    if len(data) > limit:
        raise ExtensionError(*LIMIT)
    return data


def _text(raw):
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError:
        raise ExtensionError(*BAD_SKILL) from None
    if (any(ord(c) < 32 and c not in "\n\r\t" for c in text)
            or any(c in text for c in "\x7f\x85\u2028\u2029")):
        raise ExtensionError(*BAD_SKILL)
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _parse(text):
    lines = text.split("\n")
    if lines[0].strip() == "---":
        end = next((i for i in range(1, min(len(lines), 256)) if lines[i].strip() == "---"), None)
        if end is not None and len("\n".join(lines[:end])) < 7700:
            meta = session.front_matter("\n".join(lines[:end + 1]))
            if meta.get("name") and meta.get("description") and any(line.strip() for line in lines[end + 1:]):
                return meta, lines[1:end], lines[end + 1:]
    raise ExtensionError(*BAD_SKILL)


def _encode(text):
    try:
        raw = text.encode("utf-8")
    except UnicodeError:
        raise ExtensionError(*BAD_SKILL) from None
    if len(raw) > SKILL_LIMIT:
        raise ExtensionError(*LIMIT)
    return raw


def _draft(text, name, discoverable):
    if not isinstance(text, str) or type(discoverable) is not bool:
        raise ExtensionError(*BAD_SKILL)
    meta, header, body = _parse(_text(_encode(text)))
    if meta["name"] != name:
        raise ExtensionError(400, "Keep the current name in SKILL.md, or use the private name for a new skill.",
                             "Mantenha o nome atual no SKILL.md ou use o nome privado em uma nova skill.")
    kept = []
    dropping = False
    for line in header:
        if dropping and line[:1] in (" ", "\t"):
            continue
        dropping = bool(re.match(r"^\s*" + INVOCATION + r"\s*:", line))
        if not dropping:
            kept.append(line)
    flag = INVOCATION + (": false" if discoverable else ": true")
    return _encode("\n".join(["---", *kept, flag, "---", *body]))


def _tokens(text):
    return (len(text.encode("utf-8")) + 3) // 4


def _impact(path, raw):
    if raw is None:
        return {"file_tokens": 0, "context_tokens": 0, "discoverable": False}
    text = _text(raw)
    meta = session.front_matter(text[:8000])
    discoverable = session._model_invocation(meta.get(INVOCATION))
    desc = " ".join(meta.get("description", "").split())[:500]
    row = f"- {meta.get('name') or path.parent.name}: {desc} ({path})\n"
    return {"file_tokens": _tokens(text), "context_tokens": _tokens(row) if discoverable else 0,
            "discoverable": discoverable}


def _entries(path):
    names = []
    for item in path.iterdir():
        if len(names) >= MAX_ENTRIES:
            raise ExtensionError(*LIMIT)
        names.append(item)
    return sorted(names, key=lambda p: p.name.casefold())


def _bundle(value):
    if (not isinstance(value, str) or not value or len(value) > 2000 or any(ord(c) < 32 for c in value)
            or value.startswith(("\\\\", "//"))):
        raise ExtensionError(*UNSAFE)
    chosen = Path(value)
    if (not chosen.is_absolute() or any(p == ".." or ":" in p or p.endswith((".", " "))
                                        or PureWindowsPath(p).is_reserved() or any(c in p for c in '<>"|?*')
                                        for p in chosen.parts[1:])):
        raise ExtensionError(*UNSAFE)
    root = chosen
    if chosen.name == "plugin.json" and chosen.parent.name == ".codex-plugin":
        root = chosen.parent.parent
    _directory(root)
    raw = _read(root / ".codex-plugin" / "plugin.json", 64 * 1024)
    try:
        data = json.loads(raw)
        plugin = data["name"]
        declared = data.get("skills", "skills")
        if not isinstance(plugin, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,99}", plugin):
            raise ValueError
        if not isinstance(declared, str):
            raise ValueError
    except (ValueError, KeyError, TypeError, RecursionError):
        raise ExtensionError(400, "Use a Codex plugin manifest with a name and a relative skills directory.",
                             "Use um manifesto de plugin Codex com nome e diretório relativo de skills.") from None
    relative = declared.removeprefix("./").removesuffix("/").split("/")
    if not all(_component(piece) and not PRIVATE.search(piece) for piece in relative):
        raise ExtensionError(*UNSAFE)
    skills = root.joinpath(*relative)
    _directory(skills)
    return plugin, skills


def _parents(files):
    return {p.as_posix() for name in files for p in Path(name).parents if p != Path(".")}


def _unique_paths(names):
    names = [*names, *_parents(names)]
    if len({name.casefold() for name in names}) != len(names):
        raise ExtensionError(*UNSAFE)


def _tree(folder, *, importing, selected=()):
    """Bound the tree; only read opted-in attachments from the source."""
    _directory(folder)
    files, candidates, dirs = {}, {}, set()
    pending = [(folder, ())]
    entries, total = 0, 0
    while pending:
        current, parent = pending.pop()
        _directory(current)
        for item in _entries(current):
            entries += 1
            if entries >= MAX_ENTRIES:
                raise ExtensionError(*LIMIT)
            parts = (*parent, item.name)
            key = "/".join(parts)
            if not importing and key == RECEIPT:
                continue
            if importing:
                if len(parts) == 1 and item.name not in (SKILL, *ASSET_DIRS):
                    continue
                if len(parts) > 1 and (item.name.startswith(".") or PRIVATE.search(item.name)):
                    continue
                if len(parts) > 1 and not _component(item.name):
                    raise ExtensionError(*UNSAFE)
            info = _info(item)
            if stat.S_ISDIR(info.st_mode) and key != SKILL:
                if len(parts) > 8:
                    raise ExtensionError(*LIMIT)
                if not importing:
                    dirs.add(key)
                pending.append((item, parts))
                continue
            if key != SKILL and (len(parts) == 1 or item.suffix.lower() not in ASSET_TYPES):
                if importing:
                    continue
                raise ExtensionError(*DIVERGED)
            if importing and key != SKILL:
                if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
                    raise ExtensionError(*UNSAFE)
                if info.st_size > ASSET_LIMIT:
                    continue
                candidates[key] = info.st_size
                if key not in selected:
                    continue
            raw = _read(item, SKILL_LIMIT if key == SKILL else ASSET_LIMIT)
            total += len(raw)
            if total > TOTAL_LIMIT:
                raise ExtensionError(*LIMIT)
            if importing:
                _text(raw)
            files[key] = raw
    if SKILL not in files:
        raise ExtensionError(*MISSING)
    implied = _parents(files)
    if not importing and dirs != implied:
        raise ExtensionError(*DIVERGED)
    _unique_paths({SKILL, *candidates} if importing else files)
    return files, candidates


def _fingerprint(files):
    return _hash(_json({name: _hash(raw) for name, raw in files.items()}))


def _receipt(folder):
    raw = _read(folder / RECEIPT, 4096, missing=True)
    if raw is None:
        return None
    try:
        record = json.loads(raw)
        if (record["schema"] != 1 or not isinstance(record["plugin"], str) or not isinstance(record["skill"], str)
                or not re.fullmatch("[0-9a-f]{64}", record["snapshot"])):
            raise ValueError
        return record
    except (TypeError, KeyError, ValueError, RecursionError):
        raise ExtensionError(*DIVERGED) from None


def _write(path, raw):
    _directory(path.parent)
    with path.open("xb") as out:
        out.write(raw)


def _replace(target, payload, before):
    temp = target.with_name(".extensions-" + uuid4().hex)
    try:
        _write(temp, payload)
        if _read(target, SKILL_LIMIT) != before:
            raise ExtensionError(*STALE)
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)


def _private_rows(root):
    rows = []
    if _directory(root, missing=True):
        for folder in sorted(root.iterdir(), key=lambda p: p.name.casefold()):
            if not usercommands.NAME.fullmatch(folder.name) or not _component(folder.name):
                continue
            try:
                target = folder / SKILL
                raw = _read(target, SKILL_LIMIT, missing=True)
                if raw is not None:
                    meta = session.front_matter(_text(raw)[:8000])
                    rows.append({"alias": folder.name, "name": meta.get("name") or folder.name,
                                 "description": " ".join(meta.get("description", "").split())[:500],
                                 "managed": _receipt(folder) is not None})
            except ExtensionError as exc:
                # A bad skill must not hide other private skills in the editor.
                if exc.status not in (400, 409, 413):
                    raise
    return rows


def _available(home, alias):
    root = home / "skills"
    if alias in RESERVED or alias in usercommands.BUILTIN or alias in usercommands.LOCAL:
        raise ExtensionError(*CONFLICT)
    if _directory(root, missing=True):
        for child in root.iterdir():
            if child.name.casefold() == alias:
                raise ExtensionError(*CONFLICT)
            if not _component(child.name):
                continue
            try:
                raw = _read(child / SKILL, SKILL_LIMIT, missing=True)
                if raw and session.front_matter(_text(raw)[:8000]).get("name", "").casefold() == alias:
                    raise ExtensionError(*CONFLICT)
            except ExtensionError as exc:
                if exc.status not in (400, 413):
                    raise
    commands = home / "commands"
    if _directory(commands, missing=True) and any(p.name.casefold() == alias + ".md" for p in commands.iterdir()):
        raise ExtensionError(*CONFLICT)


def _inspect(source):
    plugin, root = _bundle(source)
    skills = []
    for folder in _entries(root):
        if not _component(folder.name) or PRIVATE.search(folder.name):
            continue
        try:
            info = _info(folder)
            if not stat.S_ISDIR(info.st_mode):
                continue
            item = _info(folder / SKILL, missing=True)
            if item is None or not stat.S_ISREG(item.st_mode) or item.st_nlink > 1 or item.st_size > SKILL_LIMIT:
                continue
        except ExtensionError as exc:
            if exc.status != 400:
                raise
            continue
        alias = re.sub(r"[^a-z0-9_-]+", "-", folder.name.lower()).strip("-_")[:40]
        if (not usercommands.NAME.fullmatch(alias) or not _component(alias)
                or alias in RESERVED or alias in usercommands.LOCAL or alias in usercommands.BUILTIN):
            alias = "skill-" + _hash(folder.name.encode())[:10]
        skills.append({"id": folder.name, "alias": alias})
    return {"plugin": plugin, "skills": skills}


def _preview(ctl, target, before, after):
    old, new = _impact(target, before), _impact(target, after)
    cap = getattr(getattr(ctl, "agent", None), "cfg", {}).get("context_window")
    return {"before": old, "after": new, "context_delta": new["context_tokens"] - old["context_tokens"],
            "context_window": cap if type(cap) is int and cap > 0 else None}


def _edit(ctl, home, target, data):
    before = _read(target, SKILL_LIMIT, missing=True)
    revision = _hash(before) if before is not None else ""
    if revision != data.get("revision"):
        raise ExtensionError(*STALE)
    alias = target.parent.name
    if before is None:
        _available(home, alias)
    name = (session.front_matter(_text(before)[:8000]).get("name") or alias) if before is not None else alias
    after = _draft(data.get("content"), name, data.get("discoverable", False))
    impact = _preview(ctl, target, before, after)
    key = _hash(_json(["save", alias, revision, _hash(after)]))
    if data["action"] == "save":
        if data.get("preview") != key:
            raise ExtensionError(*STALE)
        with _mutation(home):
            if before is None:
                _publish(home, target.parent, {SKILL: after}, None, None)
            elif before != after:
                _replace(target, after, before)
            elif _read(target, SKILL_LIMIT) != before:
                raise ExtensionError(*STALE)
        revision = _hash(after)
    return {"alias": alias, "revision": revision, "preview": key, "content": _text(after), "impact": impact}


def _version(folder, receipt):
    if receipt is None or _receipt(folder) != receipt:
        raise ExtensionError(*DIVERGED)
    try:
        files, _ = _tree(folder, importing=False)
    except ExtensionError as exc:
        if exc.status in (404, 413):
            raise ExtensionError(*DIVERGED) from None
        raise
    if _fingerprint(files) != receipt["snapshot"]:
        raise ExtensionError(*DIVERGED)
    return files


@contextmanager
def _mutation(home):
    _directory(home, missing=True)
    auth.home()
    lock = home / ".extensions.lock"
    info = _info(lock, missing=True)
    if info is not None and (not stat.S_ISREG(info.st_mode) or info.st_nlink > 1):
        raise ExtensionError(*UNSAFE)
    try:
        with osutil.file_lock(lock, blocking=False):
            yield
    except BlockingIOError:
        raise ExtensionError(409, "Another Freehand process is changing private skills. Try again shortly.",
                             "Outro processo do Freehand está alterando skills privadas. Tente novamente em instantes."
                             ) from None


def _publish(home, folder, files, receipt, previous):
    if receipt is not None and previous == receipt:
        return None
    folder.parent.mkdir(exist_ok=True)
    _directory(folder.parent)
    stage = home / (".extensions-stage-" + uuid4().hex)
    stage.mkdir()
    ready = stage / folder.name
    backup = None
    try:
        ready.mkdir()
        for key, raw in files.items():
            target = ready.joinpath(*key.split("/"))
            target.parent.mkdir(parents=True, exist_ok=True)
            _write(target, raw)
        if receipt is not None:
            _write(ready / RECEIPT, _json(receipt) + b"\n")
        if previous is not None:
            _version(folder, previous)
            recovery = home / "extensions-recovery"
            recovery.mkdir(exist_ok=True)
            _directory(recovery)
            slot = recovery / uuid4().hex
            slot.mkdir()
            backup = slot / folder.name
            os.rename(folder, backup)
        try:
            if backup is not None:
                _version(backup, previous)
            if _info(folder, missing=True) is not None:
                raise ExtensionError(*CONFLICT)
            os.rename(ready, folder)
        except (ExtensionError, OSError):
            if backup is not None and _info(folder, missing=True) is None:
                os.rename(backup, folder)
                backup.parent.rmdir()
            raise
        return backup.parent.name if backup is not None else None
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def _source_skill(data):
    source_id = data.get("skill")
    if not isinstance(source_id, str) or not _component(source_id) or PRIVATE.search(source_id):
        raise ExtensionError(*UNSAFE)
    plugin, skills = _bundle(data.get("source"))
    return plugin, source_id, skills / source_id


def _preview_asset(data):
    name = data.get("path")
    if not isinstance(name, str) or name == SKILL:
        raise ExtensionError(*BAD_ATTACHMENTS)
    _, _, source = _source_skill(data)
    files, _ = _tree(source, importing=True, selected=(name,))
    if name not in files:
        raise ExtensionError(*MISSING)
    raw = files[name]
    return {"path": name, "bytes": len(raw), "sha256": _hash(raw), "content": _text(raw)}


def _import_skill(ctl, home, target, data):
    mode = data.get("mode") if data["action"] == "preview_import" else data["action"]
    if mode not in ("install", "sync"):
        raise ExtensionError(400, "Choose install or sync.", "Escolha instalar ou sincronizar.")
    selected = data.get("attachments", {})
    if (not isinstance(selected, dict) or len(selected) >= MAX_ENTRIES or any(
            not isinstance(name, str) or not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest)
            for name, digest in selected.items())):
        raise ExtensionError(*BAD_ATTACHMENTS)
    folder = target.parent
    before, previous, prior, local = None, None, "", {}
    plugin, source_id, source = _source_skill(data)
    if mode == "sync":
        previous = _receipt(folder)
        if not previous or (previous["plugin"], previous["skill"]) != (plugin, source_id):
            raise ExtensionError(409, "Select the original plugin and skill to sync this import.",
                                 "Selecione o plugin e a skill originais para sincronizar esta importação.")
        local = _version(folder, previous)
        prior, before = previous["snapshot"], local[SKILL]
    else:
        _available(home, folder.name)
    incoming, candidates = _tree(source, importing=True, selected=selected)
    if any(name not in candidates or _hash(incoming[name]) != digest for name, digest in selected.items()):
        raise ExtensionError(*STALE)
    source_digest = _fingerprint(incoming)
    meta, _, body = _parse(_text(incoming[SKILL]))
    description = " ".join(meta["description"].split())[:500]
    after = _encode("\n".join(["---", f"name: {folder.name}", "description: >-", "  " + description,
                               INVOCATION + ": true", "---", *body]))
    # Sync only replaces reviewed files. In particular, absence from the source is not a deletion request.
    files = {**local, **incoming, SKILL: after}
    _unique_paths(files)
    if len(files) + len(_parents(files)) > MAX_ENTRIES - 2 or sum(map(len, files.values())) > TOTAL_LIMIT:
        raise ExtensionError(*LIMIT)
    snapshot = _fingerprint(files)
    receipt = {"schema": 1, "plugin": plugin, "skill": source_id, "snapshot": snapshot}
    preview = _hash(_json([mode, folder.name, plugin, source_id, data.get("source"), prior,
                           source_digest, selected, snapshot]))
    assets = []
    for name in sorted((candidates.keys() | local.keys()) - {SKILL}):
        change = None
        if name in selected and incoming[name] != local.get(name):
            change = "update" if name in local else "add"
        elif name in local:
            change = "keep"
        size = len(incoming[name]) if name in selected else candidates.get(name)
        assets.append({"path": name, "bytes": size, "change": change, "selected": name in selected})
    result = {"alias": folder.name, "plugin": plugin, "skill": source_id, "preview": preview,
              "content": _text(after), "impact": _preview(ctl, target, before, after), "changed": prior != snapshot,
              "assets": assets, "removed": []}
    if data["action"] != "preview_import":
        if data.get("preview") != preview:
            raise ExtensionError(*STALE)
        with _mutation(home):
            if previous is not None and not result["changed"]:
                _version(folder, previous)
            result["recovery"] = _publish(home, folder, files, receipt, previous)
    return result


def _handle(ctl, home, data):
    action = data.get("action")
    if action == "list":
        return {"skills": _private_rows(home / "skills")}
    if action == "inspect":
        return _inspect(data.get("source"))
    if action == "preview_asset":
        return _preview_asset(data)
    if action not in ("read", "preview", "save", "preview_import", "install", "sync"):
        raise ExtensionError(400, "Unknown Extensions action.", "Ação de extensões desconhecida.")
    alias = _alias(data.get("alias"))
    target = home / "skills" / alias / SKILL
    if action == "read":
        raw = _read(target, SKILL_LIMIT)
        receipt = _receipt(target.parent)
        return {"alias": alias, "content": _text(raw), "revision": _hash(raw), "impact": _impact(target, raw),
                "origin": {"plugin": receipt["plugin"], "skill": receipt["skill"]} if receipt else None}
    if action in ("preview", "save"):
        return _edit(ctl, home, target, data)
    return _import_skill(ctl, home, target, data)


def handle(ctl, data):
    """Return JSON-ready data; the caller maps ExtensionError.status to its HTTP status."""
    if not isinstance(data, dict):
        raise ExtensionError(400, "Expected an object.", "Era esperado um objeto.")
    pt = str(data.get("lang", "")).lower().startswith("pt")
    try:
        with LOCK:
            try:
                # auth.home() creates and tightens permissions on the profile. Previews only read.
                home = Path(os.environ.get("FREEHAND_HOME") or Path.home() / ".freehand").absolute()
                return _handle(ctl, home, data)
            except OSError:
                raise ExtensionError(*FILESYSTEM) from None
    except ExtensionError as exc:
        if pt:
            raise ExtensionError(exc.status, exc.pt, exc.pt) from None
        raise


def command(ctl, args):
    """Extensions runs locally in ACP. JSON requests use the same preview and revision checks as the web UI."""
    args = args.strip()
    verb, _, value = args.partition(" ")
    if args.startswith("{"):
        try:
            data = json.loads(args)
        except ValueError:
            raise ExtensionError(400, "Use a valid JSON request.", "Use uma solicitação JSON válida.") from None
    elif verb == "list":
        data = {"action": "list"}
    elif verb == "inspect" and value.strip():
        data = {"action": "inspect", "source": value.strip().strip('"')}
    elif verb == "impact" and value.strip():
        data = {"action": "read", "alias": value.strip()}
    else:
        return ("/extensions list · /extensions impact <name> · /extensions inspect <bundle path>\n"
                "Use the Extensions panel to edit, preview, install or sync, or pass a JSON request to /extensions.")
    result = handle(ctl, data)
    if verb == "impact":
        result = result["impact"]
    return json.dumps(result, ensure_ascii=False, indent=2)
