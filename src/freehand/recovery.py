"""Explicit checkpoints and rollback for regular workspace files."""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import stat
import tempfile
import time
from pathlib import Path

from freehand import session
from freehand.runtime import auth, osutil
from freehand.snapshots import MAX_FILE_BYTES, SnapshotError, Snapshots, ignores_case

COMMANDS = frozenset({"checkpoint", "rollback"})
_ID = re.compile(r"[0-9a-f]{32}")
_HASH = re.compile(r"[0-9a-f]{64}")
_PREVIEW_LIMIT = 16_000
FileState = tuple[str, int]
Files = dict[str, FileState]


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("ascii")


def _display(value: str) -> str:
    return "".join(c if c == "\t" or c.isprintable() else ascii(c)[1:-1] for c in value)


def _parts(name: str) -> list[str]:
    parts = name.split("/")
    if any(not part or part in (".", "..") or part.casefold() == ".git"
           or any(c in part for c in "\\:\0\ufffd")
           or (os.name == "nt" and (part.endswith((".", " ")) or Path(part).is_reserved())) for part in parts):
        raise SnapshotError("A checkpoint contains an unsupported path.")
    return parts


class Recovery:
    def __init__(self, snaps: Snapshots) -> None:
        self.snaps = snaps
        self.directory = snaps.index.parent
        self.workdir = snaps.workdir.resolve()
        self.store = self.directory / ".state" / "recovery"
        self.receipt = self.store / "preview.json"
        self.workspace = osutil.norm_path_key(self.workdir)
        self.protected = [p.resolve() for p in (self.directory, snaps.git_dir, auth.home())]
        self.case_insensitive = os.name == "nt" or ignores_case(self.workdir)

    def _validate_names(self, names: set[str]) -> None:
        if self.case_insensitive:
            folded = set()
            for name in names:
                key = name.casefold()
                if key in folded:
                    raise SnapshotError("Case-only path changes cannot be rolled back on this file system.")
                folded.add(key)

    def _read_file(self, name: str, *, skip: bool = False) -> tuple[FileState, bytes] | None:
        path = self.workdir
        parts = _parts(name)
        for i, part in enumerate(parts):
            path = path / part
            if path in self.protected or (i and (path.parent / ".git").exists()):
                if skip:
                    return None
                raise SnapshotError(f"Protected path: {_display(name)}.")
            try:
                info = path.lstat()
            except FileNotFoundError:
                return None
            unsafe = (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                      or not (stat.S_ISDIR(info.st_mode) if i < len(parts) - 1 else stat.S_ISREG(info.st_mode)))
            if unsafe or (i == len(parts) - 1 and (info.st_size > MAX_FILE_BYTES or info.st_nlink > 1)):
                if skip:
                    return None
                raise SnapshotError(f"Unsupported or occupied path: {_display(name)}.")
        with path.open("rb") as stream:
            before = os.fstat(stream.fileno())
            data = stream.read(MAX_FILE_BYTES + 1)
            after = os.fstat(stream.fileno())
        latest = path.lstat()
        identity = [(v.st_dev, v.st_ino, v.st_size, v.st_mtime_ns, v.st_mode) for v in (info, before, after, latest)]
        if len(data) != info.st_size or len(set(identity)) != 1:
            raise SnapshotError(f"File changed while reading: {_display(name)}. Try again with the workspace idle.")
        return (_digest(data), stat.S_IMODE(info.st_mode) & 0o777), data

    def _blob(self, oid: str) -> bytes:
        try:
            with (self.store / "blobs" / oid).open("rb") as stream:
                data = stream.read(MAX_FILE_BYTES + 1)
        except OSError:
            raise SnapshotError(f"Checkpoint data is missing or unreadable ({oid[:12]}).") from None
        if len(data) > MAX_FILE_BYTES or _digest(data) != oid:
            raise SnapshotError(f"Checkpoint data did not pass its integrity check ({oid[:12]}).")
        return data

    def _write_private(self, path: Path, data: bytes) -> None:
        # Windows SMB can reject an explicit private ACL; use the session directory's inherited ACL there.
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o777 if osutil.IS_WINDOWS else 0o700)
        osutil.atomic_write_bytes(path, data, private=True, fsync=True)

    def _capture(self, *, keep: bool = False) -> Files:
        if any(self.workdir.is_relative_to(path) for path in self.protected):
            raise SnapshotError("Recovery is unavailable inside FreeHand's private storage.")
        files = {}
        for name in self.snaps.recovery_paths():
            item = self._read_file(name, skip=True)
            if item is None:
                continue
            state, data = item
            if keep:
                oid = state[0]
                blob = self.store / "blobs" / oid
                if blob.exists():
                    self._blob(oid)
                else:
                    self._write_private(blob, data)
            files[name] = state
        self._validate_names(set(files))
        return files

    def _record(self, label: str, files: Files) -> str:
        raw = _json({"version": 1, "workspace": self.workspace, "time_ns": time.time_ns(),
                     "label": label, "files": files})
        key = _digest(raw)[:32]
        self._write_private(self.store / "checkpoints" / f"{key}.json", raw)
        return key

    def _load(self, key: str) -> tuple[dict, Files]:
        if not _ID.fullmatch(key):
            raise SnapshotError("Use the full ID shown by /checkpoint.")
        try:
            raw = (self.store / "checkpoints" / f"{key}.json").read_bytes()
        except FileNotFoundError:
            raise SnapshotError("Checkpoint not found in this session.") from None
        if _digest(raw)[:32] != key:
            raise SnapshotError("The checkpoint manifest did not pass its integrity check.")
        row = json.loads(raw)
        if row["version"] != 1 or row["workspace"] != self.workspace:
            raise SnapshotError("This checkpoint belongs to a different workspace or format.")
        files = row["files"]
        for name, (oid, mode) in files.items():
            _parts(name)
            if not _HASH.fullmatch(oid) or not 0 <= mode <= 0o777:
                raise SnapshotError("The checkpoint contains an invalid file record.")
        return row, {name: tuple(item) for name, item in files.items()}

    def checkpoint(self, label: str) -> tuple[str, int]:
        with session.locked(self.directory), self.snaps._locked():
            files = self._capture(keep=True)
            return self._record(label.strip()[:200] or "Manual checkpoint", files), len(files)

    def list_checkpoints(self) -> list[tuple[str, str]]:
        with session.locked(self.directory):
            rows = []
            for path in (self.store / "checkpoints").glob("*.json"):
                try:
                    row, _ = self._load(path.stem)
                    rows.append((row["time_ns"], path.stem, row["label"]))
                except (SnapshotError, OSError, ValueError, TypeError, KeyError):
                    rows.append((0, path.stem, "Unreadable checkpoint"))
            return [(key, label) for _, key, label in sorted(rows, reverse=True)]

    def _changes(self, current: Files, target: Files) -> list[str]:
        names = current.keys() | target.keys()
        self._validate_names(names)
        return [name for name in sorted(names) if current.get(name) != target.get(name)]

    def _verified(self, name: str, expected: FileState | None) -> bytes:
        item = self._read_file(name)
        if (item[0] if item else None) != expected:
            raise SnapshotError(f"File is excluded or changed since inspection: {_display(name)}.")
        return item[1] if item else b""

    def preview(self, key: str) -> str:
        with session.locked(self.directory), self.snaps._locked():
            self.receipt.unlink(missing_ok=True)
            _, target = self._load(key)
            current = self._capture()
            changes = self._changes(current, target)
            if not changes:
                return "No workspace files would change."
            summaries = "".join(_heading(name, current.get(name), target.get(name)) for name in changes)
            if len(summaries) > _PREVIEW_LIMIT // 2:
                return (f"Rollback would change {len(changes)} files. The full file list exceeds the preview limit.\n"
                        "Apply is unavailable for this preview. Inspect and restore individual files instead.\n\n"
                        + summaries[:_PREVIEW_LIMIT // 2] + "\n[File list shortened.]")
            lines = []
            length = 0
            remaining = _PREVIEW_LIMIT - len(summaries)
            for name in changes:
                before, after = current.get(name), target.get(name)
                old = self._verified(name, before)
                new = self._blob(after[0]) if after else b""
                if length < remaining:
                    part = _diff(name, old, new, before, after)
                    lines.append(part[:remaining - length])
                    length += len(part)
            self._write_private(self.receipt, _json([key, _digest(_json(current))]))
            return (f"Rollback preview for {key}: {len(changes)} file(s).\n"
                    f"Review the changes, then run /rollback {key} --apply. A recovery checkpoint is saved first.\n\n"
                    + summaries + "\n" + "".join(lines)
                    + ("\n[Diff details shortened.]" if length >= remaining else ""))

    def apply(self, key: str) -> tuple[str | None, int]:
        with session.locked(self.directory), self.snaps._locked():
            _, target = self._load(key)
            try:
                receipt = json.loads(self.receipt.read_bytes())
            except (FileNotFoundError, ValueError):
                receipt = None
            if not isinstance(receipt, list) or len(receipt) != 2 or receipt[0] != key:
                raise SnapshotError(f"Preview first with /rollback {key}.")
            current = self._capture()
            if receipt[1] != _digest(_json(current)):
                raise SnapshotError(f"Workspace changed after preview. Run /rollback {key} again to review it.")
            changes = self._changes(current, target)
            for name in changes:
                self._verified(name, current.get(name))
                if name in target:
                    self._blob(target[name][0])
            if not changes:
                return None, 0
            if self._capture(keep=True) != current:
                raise SnapshotError("Workspace changed while making the backup. Preview again before applying.")
            backup = self._record(f"Before rollback to {key}", current)
            self.receipt.unlink()
            try:
                for name in changes:
                    result = target.get(name)
                    self._verified(name, current.get(name))
                    path = self.workdir / name
                    if result is None:
                        path.unlink()
                    else:
                        _replace(path, self._blob(result[0]), result[1], existing=name in current)
            except (OSError, SnapshotError):
                raise SnapshotError(f"Rollback stopped; some files may already have changed. "
                                    f"Recovery checkpoint: {backup}. Preview it with /rollback {backup}.") from None
            return backup, len(changes)


def _replace(path: Path, data: bytes, mode: int, *, existing: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".freehand-restore-", dir=path.parent)
    temp = Path(tmp)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temp, mode)
        if existing:
            osutil.replace_file(temp, path)
        elif os.name == "nt":
            temp.rename(path)  # Windows rename fails if another process created the destination.
        else:
            os.link(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def _heading(name: str, before: FileState | None, after: FileState | None) -> str:
    action = "add" if before is None else "delete" if after is None else "modify"
    return f"{action}: {_display(name)}\n"


def _diff(name: str, old: bytes, new: bytes, before: FileState | None, after: FileState | None) -> str:
    shown = _display(name)
    header = _heading(name, before, after)
    if before and after and before[1] != after[1]:
        header += f"  mode {before[1]:03o} → {after[1]:03o}\n"
    if old == new:
        return header
    if max(len(old), len(new)) > 64_000 or b"\0" in old or b"\0" in new:
        return header + f"  content changed ({len(old)} → {len(new)} bytes; diff unavailable)\n"
    try:
        lines = difflib.unified_diff(old.decode("utf-8").splitlines(keepends=True),
                                     new.decode("utf-8").splitlines(keepends=True),
                                     fromfile=shown if before else "/dev/null", tofile=shown if after else "/dev/null")
        return header + "".join(_display(line.removesuffix("\n")) + "\n" for line in lines)
    except UnicodeDecodeError:
        return header + f"  binary content changed ({len(old)} → {len(new)} bytes)\n"


def run(snaps: Snapshots, name: str, args: str) -> str:
    """Run a recovery slash command on an idle session; return display text for local UI only."""
    try:
        recovery = Recovery(snaps)
        if name == "checkpoint":
            if args.strip() == "--list":
                rows = recovery.list_checkpoints()[:40]
                return "\n".join(f"{key}  {_display(label)}" for key, label in rows) or "No manual checkpoints."
            key, count = recovery.checkpoint(args)
            return f"Checkpoint {key} saved ({count} files). Preview with /rollback {key}."
        if name == "rollback":
            words = args.split()
            if not words or words[0].startswith("-") or words[1:] not in ([], ["--apply"]):
                return "Use /rollback <id> [--apply]."
            if len(words) == 1:
                return recovery.preview(words[0])
            backup, count = recovery.apply(words[0])
            return (f"Rollback applied to {count} file(s). Recovery checkpoint: {backup}."
                    if backup else "No workspace files changed.")
    except (SnapshotError, session.SessionLocked) as exc:
        return str(exc)
    except (OSError, ValueError, TypeError, KeyError):
        return "Recovery could not read or write its files. Check permissions and run /checkpoint --list."
    raise ValueError(f"Unknown recovery command: {name}")
