"""Avoid a second SMB walk when Git must handle the worktree layout."""
from pathlib import Path
import stat

from freehand.runtime import osutil


def native(root, db):
    for name in (".git", ".gitattributes"):
        if (root / name).exists():
            return True
    try:
        relative = Path((db / "network-layout").read_text(encoding="utf-8"))
        if relative.anchor or ".." in relative.parts or not relative.parts:
            return False
        info = (root / relative).lstat()
    except (OSError, ValueError):
        return False
    return (relative.name.lower() in {".git", ".gitattributes"}
            or stat.S_ISLNK(info.st_mode)
            or bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT))


def remember(db, relative):
    # A hint in the private store, revalidated on each capture. Concurrent discoveries are equivalent.
    try:
        osutil.atomic_write_text(db / "network-layout", relative)
    except (OSError, UnicodeError):
        pass
