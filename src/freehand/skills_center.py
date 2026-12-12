"""A local Codex catalog and explicitly invoked Freehand imports."""
from __future__ import annotations

import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import tempfile
import threading
import time
import unicodedata
from pathlib import Path, PureWindowsPath

from freehand import session, usercommands
from freehand.runtime import osutil

MAX_SKILL_BYTES = 1_000_000
FRONT = re.compile(r"^---[ \t]*\n.*?^---[ \t]*(?:\n|$)", re.M | re.S)
LEGACY = re.compile(r"^Origem no Codex: (.+?)\. Resolva scripts, referências e caminhos relativos", re.M)


class SkillsCenterError(Exception):
    def __init__(self, message, status=409):
        super().__init__(message)
        self.status = status


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _source_id(path):
    return _digest(os.path.normcase(os.path.normpath(path)).encode())


def _valid_alias(alias):
    return (isinstance(alias, str) and usercommands.NAME.fullmatch(alias)
            and not PureWindowsPath(alias).is_reserved())


def _atomic_write(path, data, *, create=False):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        tmp = Path(file.name)
        file.write(data)
    try:
        if create:                                 # publish without clobbering a concurrent manual creation
            (os.rename if os.name == "nt" else os.link)(tmp, path)
        else:
            os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def codex_catalog():
    """Use the installed app-server's own skill discovery (including plugins)."""
    exe = shutil.which(os.environ.get("FREEHAND_CODEX_EXE") or "codex")
    if not exe:
        raise SkillsCenterError("Codex CLI not found. Put it on PATH or set FREEHAND_CODEX_EXE.", 503)
    with osutil.scratch_directory("freehand-skills-") as neutral:
        try:
            proc = subprocess.Popen([exe, "app-server", "--listen", "stdio://"], cwd=neutral,
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError:
            raise SkillsCenterError("Could not start the Codex CLI.", 503) from None
        with proc:
            lines = queue.Queue()

            def read():
                for line in proc.stdout:
                    lines.put(line)
                lines.put(None)

            threading.Thread(target=read, daemon=True).start()
            deadline = time.monotonic() + 40

            def send(method, params, rid=None):
                message = {"method": method, "params": params}
                if rid is not None:
                    message["id"] = rid
                proc.stdin.write(json.dumps(message).encode() + b"\n")
                proc.stdin.flush()
                while rid is not None:
                    line = lines.get(timeout=max(0, deadline - time.monotonic()))
                    if line is None:
                        raise EOFError
                    reply = json.loads(line)
                    if reply.get("id") == rid:
                        return reply["result"]

            try:
                send("initialize", {"clientInfo": {"name": "freehand_skills", "title": "Freehand", "version": "1"},
                                    "capabilities": {"experimentalApi": True}}, 1)
                send("initialized", {})
                reply = send("skills/list", {"cwds": [neutral], "forceReload": True}, 2)
                result = reply["data"][0]
                if not isinstance(result["skills"], list):
                    raise ValueError
                return result["skills"], len(result.get("errors", []))
            except queue.Empty:
                raise SkillsCenterError("Codex skills discovery timed out.", 504) from None
            except (ValueError, IndexError, AttributeError, KeyError, TypeError, EOFError, OSError):
                raise SkillsCenterError("Codex could not list skills. Check that the CLI supports app-server.",
                                        502) from None
            finally:
                proc.stdin.close()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def _read_skill(path):
    with path.open("rb") as file:
        return file.read(MAX_SKILL_BYTES + 1)


class SkillsCenter:
    def __init__(self, home: Path, discover=codex_catalog, reserved=()):
        self.home = home.resolve()
        self.root = self.home / "skills"
        self.state = self.home / "skills-center.json"
        self.discover = discover
        self.reserved = set(usercommands.BUILTIN) | set(reserved)
        self.lock = threading.Lock()

    def _load(self):
        try:
            data = json.loads(self.state.read_bytes())
        except FileNotFoundError:
            return {"scanned": False, "errors": 0, "entries": {}}
        except (OSError, ValueError):
            raise SkillsCenterError("Could not read the Skills Center catalog.") from None
        if not isinstance(data, dict) or not isinstance(data.get("entries"), dict):
            raise SkillsCenterError("Invalid Skills Center catalog.")
        return data

    def _local(self):
        """Reserve manual directory names, frontmatter aliases and user commands."""
        names = self.reserved | {f.stem.lower() for f in (self.home / "commands").glob("*.md")}
        legacy = {}
        for folder in self.root.iterdir() if self.root.is_dir() else ():
            skill = folder / "SKILL.md"
            if skill.exists() or skill.is_symlink():
                names.add(folder.name.lower())
            if not skill.is_file():
                continue
            try:
                with skill.open("rb") as file:
                    head = file.read(8192).decode("utf-8-sig", errors="replace")
            except OSError:
                continue
            alias = session.front_matter(head).get("name") or folder.name
            names.add(alias.lower())
            if match := LEGACY.search(head):
                legacy.setdefault(_source_id(match[1]), alias)
        return names, legacy

    def _target(self, alias):
        if not _valid_alias(alias):
            raise SkillsCenterError("Choose a valid alias: 1–40 lowercase letters, digits, _ or -.", 400)
        path = self.root / alias / "SKILL.md"
        if path.resolve() != path or any(p.is_symlink() for p in (self.root, path.parent, path)):
            raise SkillsCenterError("A linked skill cannot be managed here.")
        return path

    def _status(self, row, legacy_alias):
        if legacy_alias and not row.get("installed"):
            return "local"
        if not row.get("installed"):
            return "inactive"
        try:
            path = self._target(row["alias"])
            return "active" if _digest(_read_skill(path)) == row["installed"] else "modified"
        except FileNotFoundError:
            return "missing"
        except (OSError, RuntimeError, SkillsCenterError):
            return "modified"

    def _legacy_alias(self, row, legacy):
        return legacy.get(_source_id(row["source"])) or legacy.get(row.get("legacy_source"))

    def _view(self, data, legacy):
        rows = []
        for key, row in data["entries"].items():
            local = self._legacy_alias(row, legacy)
            rows.append({"id": key, "name": row["name"], "description": row["description"],
                         "alias": local or row.get("alias", ""), "available": row["available"],
                         "origin": row.get("origin", ""),
                         "status": self._status(row, local)})
        return {"scanned": data["scanned"], "errors": data["errors"],
                "skills": sorted(rows, key=lambda row: (row["name"].casefold(), row["alias"], row["id"]))}

    def list(self):
        with self.lock:
            return self._view(self._load(), self._local()[1])

    def _scan(self, data, legacy):
        catalog, errors = self.discover()
        previous = data["entries"]
        entries = {key: dict(row, available=False) for key, row in previous.items()
                   if row.get("alias") or self._legacy_alias(row, legacy)}
        for skill in catalog:
            if not isinstance(skill, dict) or skill.get("enabled") is not True:
                continue
            source, name = skill.get("path"), skill.get("name")
            if not isinstance(source, str) or not isinstance(name, str) or not name.strip():
                continue
            path = Path(source)
            if not path.is_absolute() or path.name != "SKILL.md" or str(skill.get("scope", "")).lower() == "repo":
                continue
            plugin = skill.get("pluginId")
            key = (_digest(json.dumps([plugin, name]).encode())
                   if isinstance(plugin, str) and plugin else _source_id(source))
            prior = previous.get(key, {})
            legacy_source = _source_id(source)
            if legacy_source not in legacy and prior:
                legacy_source = prior.get("legacy_source") or _source_id(prior["source"])
            desc = skill.get("description")
            origin = plugin or skill.get("scope")
            entries[key] = {**prior, "source": source, "name": name.strip()[:200],
                            "description": " ".join(desc.split())[:500] if isinstance(desc, str) else "",
                            "origin": origin[:120] if isinstance(origin, str) else "",
                            "available": True}
            if legacy_source in legacy:
                entries[key]["legacy_source"] = legacy_source
        data.update(entries=entries, scanned=True, errors=errors)

    def _payload(self, row, alias):
        src = Path(row["source"])
        try:
            if not src.is_absolute() or src.name != "SKILL.md" or not src.is_file():
                raise FileNotFoundError
            raw = _read_skill(src)
            if len(raw) > MAX_SKILL_BYTES:
                raise SkillsCenterError("Codex skill exceeds the 1 MB import limit.", 413)
            text = raw.decode("utf-8-sig").replace("\r\n", "\n").lstrip()
        except (OSError, UnicodeError):
            raise SkillsCenterError("Could not read the Codex skill. Refresh the catalog and try again.") from None
        if not (match := FRONT.match(text)):
            raise SkillsCenterError("The Codex skill has no valid frontmatter.")
        desc = row["description"]
        return (f"---\nname: {alias}\ndescription: >-\n  {desc}\ndisable-model-invocation: true\n---\n\n"
                f"Original Codex skill: {src}. Resolve relative references from its directory.\n\n"
                f"{text[match.end():].lstrip()}").encode()

    def _alias(self, row, key, wanted, occupied):
        if wanted is not None:
            if wanted in occupied:
                raise SkillsCenterError("This alias is already in use. Choose another alias.")
            return wanted
        base = unicodedata.normalize("NFKD", row["name"].replace(":", "--")).encode("ascii", "ignore").decode()
        base = re.sub(r"[^a-z0-9_-]+", "-", base.lower()).strip("-_") or "skill"
        alias = base
        for length in (7, 12, 20, 39):
            if _valid_alias(alias) and alias not in occupied:
                return alias
            alias = f"{base[:39 - length].rstrip('-_')}-{key[:length]}" if length < 39 else f"s{key[:39]}"
        if alias in occupied:
            raise SkillsCenterError("Choose another alias for this skill.")
        return alias

    def _change(self, data, request, names, legacy):
        action, key = request.get("action"), request.get("id")
        if not isinstance(key, str) or key not in data["entries"]:
            raise SkillsCenterError("Unknown Codex skill. Refresh the catalog.", 404)
        if "alias" in request and not _valid_alias(request["alias"]):
            raise SkillsCenterError("Choose a valid alias: 1–40 lowercase letters, digits, _ or -.", 400)
        row = data["entries"][key]
        status = self._status(row, self._legacy_alias(row, legacy))
        if status in ("modified", "local"):
            raise SkillsCenterError("This skill is controlled by a local file. The center will leave it unchanged.")
        if action == "deactivate":
            if status == "active":
                self._target(row["alias"]).unlink()
            row.pop("installed", None)
            return
        if not row["available"]:
            raise SkillsCenterError("This skill is no longer available from Codex.")
        if action == "sync" and status != "active":
            raise SkillsCenterError("Activate the skill before syncing it.")
        if action == "activate" and status == "active":
            if request.get("alias") not in (None, row["alias"]):
                raise SkillsCenterError("Deactivate the skill before changing its alias.")
            return
        if status == "active":
            alias = row["alias"]
        else:
            used = names | {r["alias"] for k, r in data["entries"].items() if k != key and r.get("alias")}
            alias = self._alias(row, key, request.get("alias", row.get("alias")), used)
        target = self._target(alias)
        payload = self._payload(row, alias)
        digest = _digest(payload)
        if digest != row.get("installed") or status != "active":
            target.parent.mkdir(parents=True, exist_ok=True)
            _atomic_write(target, payload, create=status != "active")
        row.update(alias=alias, installed=digest)

    def apply(self, request):
        action = request.get("action")
        if action not in ("scan", "activate", "deactivate", "sync"):
            raise SkillsCenterError("Unknown Skills Center action.", 400)
        with self.lock:
            data = self._load()
            try:
                self.home.mkdir(parents=True, exist_ok=True)
                names, legacy = self._local()
                if action == "scan":
                    self._scan(data, legacy)
                else:
                    self._change(data, request, names, legacy)
                _atomic_write(self.state, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())
            except (OSError, RuntimeError):
                raise SkillsCenterError("Could not update Skills Center files. Check local file permissions.") from None
            return self._view(data, legacy)
