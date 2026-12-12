"""Private, atomic MCP OAuth credential storage with cross-process refresh locking."""
from __future__ import annotations

import json
import os
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path


class OAuthError(Exception):
    """A fixed, safe-to-display OAuth diagnostic."""


def _dpapi(data: bytes, protect: bool) -> bytes:
    import ctypes as c
    from ctypes import wintypes as w

    class Blob(c.Structure):
        _fields_ = [("length", w.DWORD), ("data", c.POINTER(c.c_ubyte))]

    buf = (c.c_ubyte * len(data)).from_buffer_copy(data)
    source, result = Blob(len(data), buf), Blob()
    crypt = c.WinDLL("crypt32", use_last_error=True)
    fn = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    fn.argtypes = [c.POINTER(Blob), c.c_void_p, c.c_void_p, c.c_void_p, c.c_void_p, w.DWORD, c.POINTER(Blob)]
    fn.restype = w.BOOL
    if not fn(c.byref(source), None, None, None, None, 1, c.byref(result)):
        raise OAuthError("Windows could not protect or unlock the MCP OAuth credentials.")
    try:
        return c.string_at(result.data, result.length)
    finally:
        if not protect:
            c.memset(result.data, 0, result.length)
        free = c.WinDLL("kernel32").LocalFree
        free.argtypes, free.restype = [c.c_void_p], c.c_void_p
        free(result.data)


class TokenStore:
    def __init__(self, home: Path, key: str):
        self.directory = home / "mcp-oauth"
        self.path = self.directory / (key + ".bin")
        self.lock = self.directory / (key + ".lock")
        self.key = key

    @staticmethod
    def _check(path: Path, directory: bool = False) -> None:
        info = path.lstat()
        right_type = stat.S_ISDIR if directory else stat.S_ISREG
        if not right_type(info.st_mode) or (os.name != "nt" and (
                info.st_uid != os.getuid() or info.st_mode & 0o077)):
            raise OAuthError("The MCP OAuth credential store is not private.")

    def exists(self) -> bool:
        try:
            self._check(self.directory, directory=True)
            return True
        except FileNotFoundError:
            return False
        except OSError:
            raise OAuthError("The MCP OAuth credential store could not be accessed.") from None

    @contextmanager
    def locked(self, create: bool = False, *, refresh: bool = False):
        fd = None
        try:
            if create:
                self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            self._check(self.directory, directory=True)
            lock = self.lock.with_suffix(".refresh.lock") if refresh else self.lock
            fd = os.open(lock, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
            self._check(lock)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        except OSError:
            raise OAuthError("The MCP OAuth credential store could not be accessed.") from None
        finally:
            if fd is not None:
                os.close(fd)

    @property
    def _generation_path(self) -> Path:
        return self.path.with_suffix(".generation")

    def generation(self) -> str | None:
        # Call under the credential lock. A missing marker is the original generation.
        try:
            self._check(self._generation_path)
            with self._generation_path.open("rb") as handle:
                marker = handle.read(17)
        except FileNotFoundError:
            return None
        if len(marker) != 16:
            raise OAuthError("The MCP OAuth sign-out marker is invalid. Sign out and sign in again.")
        return marker.hex()

    def require_generation(self, expected: str | None) -> None:
        if self.generation() != expected:
            raise OAuthError("The MCP OAuth sign-in changed. Sign in again.")

    def invalidate(self) -> None:
        # Publish the new generation before unlinking, so an interrupted unlink cannot revive the record.
        self._replace(self._generation_path, os.urandom(16))
        self.delete()

    def read(self) -> dict | None:
        try:
            self._check(self.directory, directory=True)
            self._check(self.path)
            with self.path.open("rb") as source:
                raw = source.read(262145)
            if len(raw) > 262144:
                raise ValueError
            data = json.loads(_dpapi(raw, False) if os.name == "nt" else raw)
            if not isinstance(data, dict) or data.get("key") != self.key or data.get("version") != 1:
                raise ValueError
            return data if data.get("generation") == self.generation() else None
        except FileNotFoundError:
            return None
        except (OSError, ValueError, RecursionError):
            raise OAuthError("The MCP OAuth credentials could not be read.") from None

    def write(self, data: dict) -> None:
        self.require_generation(data.get("generation"))
        raw = json.dumps({**data, "key": self.key, "version": 1}, allow_nan=False).encode("utf-8")
        if os.name == "nt":
            raw = _dpapi(raw, True)
        self._replace(self.path, raw)

    def _replace(self, path: Path, raw: bytes) -> None:
        fd, temporary = tempfile.mkstemp(dir=self.directory)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(raw)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)

    def delete(self) -> None:
        self.path.unlink(missing_ok=True)
