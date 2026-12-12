"""Atomic snapshots with a single supervisor writer, including across processes."""
from __future__ import annotations

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
import time

if os.name == "nt":
    import msvcrt
else:
    import fcntl

_SCHEMA = 1
_MAX_BYTES = 2_000_000


class SwarmStore:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.root.mkdir(mode=0o777 if os.name == "nt" else 0o700, parents=True, exist_ok=True)
        lock_path = self.root / "supervisor.lock"
        if lock_path.is_symlink():
            raise RuntimeError("The swarm lock must be a regular file in its state directory.")
        self._file = lock_path.open("a+b")
        try:
            self._file.seek(0)
            if os.name == "nt":
                msvcrt.locking(self._file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(self._file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self._file.close()
            raise RuntimeError("The swarm state directory is locked or does not support writer locking.") from None

    def close(self):
        self._file.close()

    def read(self, name):
        path = self.root / name
        try:
            if path.is_symlink():
                raise ValueError("linked state")
            with path.open("rb") as stream:
                data = stream.read(_MAX_BYTES + 1)
            if len(data) > _MAX_BYTES:
                raise ValueError("oversized state")
            record = json.loads(data)
            if not isinstance(record, dict) or record.get("schema") != _SCHEMA:
                raise ValueError("unknown schema")
            if not isinstance(record.get("record"), dict):
                raise ValueError("invalid state record")
            return record["record"]
        except FileNotFoundError:
            return None
        except (ValueError, RecursionError):
            raise RuntimeError(f"Cannot read swarm state file {name}; it was left intact.") from None

    def write(self, name, record):
        data = json.dumps({"schema": _SCHEMA, "record": record}, ensure_ascii=False, allow_nan=False).encode("utf-8")
        if len(data) > _MAX_BYTES:
            raise ValueError("Swarm state exceeds the snapshot size limit.")
        destination = self.root / name
        if destination.is_symlink():
            raise OSError("Cannot replace a linked swarm checkpoint.")
        for attempt in range(6):
            try:
                self._publish(data, destination)
                return
            except OSError as exc:
                # An antivirus reader or a network share can temporarily reject atomic replacement on Windows.
                if attempt == 5 or getattr(exc, "winerror", None) not in (5, 6, 32, 33, 59):
                    raise
                time.sleep(0.05 * (attempt + 1))

    def _publish(self, data, destination):
        tmp = None
        try:
            with NamedTemporaryFile(dir=self.root, prefix=".swarm-", suffix=".tmp", delete=False) as stream:
                tmp = Path(stream.name)
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(tmp, destination)
            if os.name != "nt":
                fd = os.open(self.root, os.O_RDONLY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)
