"""Network snapshot regression tests. Use temporary work trees, never a real network share."""
import os
import tempfile
from pathlib import Path

import pytest

from freehand import network_snapshots as network
from freehand.snapshots import MAX_FILE_BYTES, SnapshotConflict, Snapshots, SnapshotError


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(network, "remote", lambda path: True)
    work = tmp_path / "work"
    work.mkdir()
    folder = tmp_path / "session"
    folder.mkdir()
    return Snapshots(folder, work)


def test_restore_binary_unicode_and_ignored_paths(repo):
    root = repo.workdir
    docs = root / "notas técnicas"
    docs.mkdir()
    (docs / ".gitignore").write_text("*.secret\n")
    (docs / "private.secret").write_text("private")
    (root / "big").write_bytes(b"x" * (MAX_FILE_BYTES + 1))
    (root / "node_modules").mkdir()
    (root / "node_modules" / "skip").write_text("generated")
    a = docs / " ação.txt"
    a.write_bytes(b"original\n")
    b = root / "binary"
    b.write_bytes(bytes(range(256)))
    start = repo.checkpoint("first\nlabel")
    assert start, repo.disabled
    assert set(repo._git("ls-tree", "-r", "--name-only", "-z", start).split("\0")[:-1]) == {
        "notas técnicas/.gitignore", "notas técnicas/ ação.txt", "binary"}
    a.write_bytes(b"changed\r\n")
    b.unlink()
    (root / "new").write_text("added")
    end = repo.diff(start)
    repo.finish(start, end["to"])
    assert len(end["files"]) == 3
    repo.undo(require_end=True)
    assert a.read_bytes() == b"original\n"
    assert b.read_bytes() == bytes(range(256))
    assert not (root / "new").exists()
    assert (docs / "private.secret").read_text() == "private"


def test_incremental_reopen_and_no_false_deletions(repo, monkeypatch):
    root = repo.workdir
    (root / "private").mkdir()
    (root / "private" / "file").write_bytes(b"old")
    first = repo.checkpoint("one")
    assert first, repo.disabled
    again = Snapshots(repo.index.parent, root)
    with monkeypatch.context() as m:
        m.setattr(network, "_read", lambda *a: pytest.fail("unchanged file reread"))
        assert not again.diff(first)["files"]
    scan = network.os.scandir

    def denied(path):
        if Path(path) == root / "private":
            raise PermissionError("offline")
        return scan(path)

    with monkeypatch.context() as m:
        m.setattr(network.os, "scandir", denied)
        assert again.checkpoint("offline") is None
        assert "previously saved" in again.disabled
        assert again.entries()[-1]["commit"] == first
    assert not repo.diff(first)["files"]


def test_unreadable_untracked_and_ignore_global(repo, monkeypatch):
    root = repo.workdir
    (root / "ok").write_text("safe")
    (root / "another").write_text("private")
    (repo.git_dir.parent / "outside").mkdir(parents=True)
    rules = repo.git_dir.parent / "outside" / "ignore"
    rules.write_text("another\n")
    repo._initialize()
    repo._git("config", "core.excludesFile", rules.as_posix())
    scan = network._scan
    monkeypatch.setattr(network, "_scan", lambda *args: (scan(*args)[0], ["hidden/"]))
    head = repo.checkpoint("initial")
    assert head and len(repo.unavailable) == 1
    assert repo._git("ls-tree", "-r", "--name-only", head).strip() == "ok"
    monkeypatch.setattr(network, "_scan", scan)
    (root / "hidden").mkdir()
    (root / "hidden" / "restored").write_bytes(b"user")
    with pytest.raises(SnapshotError, match="reappeared"):
        repo.diff(head)


def test_read_failure_keeps_last_checkpoint(repo, monkeypatch):
    target = repo.workdir / "file"
    target.write_text("old")
    head = repo.checkpoint("safe")
    assert head
    target.write_text("modified")

    def fail(*args):
        raise OSError("file changed")

    with monkeypatch.context() as m:
        m.setattr(network, "_read", fail)
        with pytest.raises((OSError, SnapshotError)):
            repo.diff(head)
    assert repo._git("rev-parse", "HEAD").strip() == head
    assert repo.diff(head)["files"][0]["status"] == "M"


def test_remote_special_layout_uses_native_git(repo):
    (repo.workdir / ".gitattributes").write_text("*.txt text\n")
    assert network._scan(repo.workdir, set()) is None


def test_undo_detects_same_metadata_conflict_without_shared_temp(repo, monkeypatch):
    path = repo.workdir / "hello"
    path.write_bytes(b"before")
    head = repo.checkpoint("edit")
    path.write_bytes(b"after")
    end = repo.diff(head)["to"]
    repo.finish(head, end)
    stamp = path.stat()
    path.write_bytes(b"other")
    os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    monkeypatch.setattr(tempfile, "tempdir", str(repo.workdir / "missing-temp"))
    with pytest.raises(SnapshotConflict):
        repo.undo(require_end=True)
    assert path.read_bytes() == b"other"
    assert repo.entries()[-1]["commit"] == head
