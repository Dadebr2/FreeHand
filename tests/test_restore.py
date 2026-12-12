import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from freehand import recovery, session
from freehand.runtime import osutil
from freehand.snapshots import MAX_FILE_BYTES, SnapshotError, Snapshots


@pytest.fixture
def workspace(tmp_path, isolated_home):
    folder = tmp_path / "project"
    folder.mkdir()
    directory = isolated_home / "sessions" / "restoring"
    directory.mkdir(parents=True)
    return folder, directory, Snapshots(directory, folder)


def test_rollback_is_local_requires_preview_and_has_an_exact_recovery_point(workspace):
    folder, directory, snaps = workspace
    (folder / ".gitignore").write_bytes(b"ignored.dat\n")
    (folder / "report.txt").write_bytes(b"first\r\n")
    (folder / "gone.txt").write_bytes(b"restore me\n")
    (folder / "ignored.dat").write_bytes(b"keep")
    session_bytes = b'{"items":[]}'
    (directory / "transcript.json").write_bytes(session_bytes)
    checkpoint = recovery.run(snaps, "checkpoint", "before changes").split()[1]
    (folder / "report.txt").write_bytes(b"second\r\n")
    (folder / "gone.txt").unlink()
    (folder / "new.bin").write_bytes(b"\0\x01")
    assert "Preview first" in recovery.run(snaps, "rollback", checkpoint + " --apply")
    preview = recovery.run(snaps, "rollback", checkpoint)
    assert "-second" in preview and "+first" in preview and "add: gone.txt" in preview
    assert "delete: new.bin" in preview and "ignored.dat" not in preview
    assert (folder / "report.txt").read_bytes() == b"second\r\n"
    assert not (folder / "gone.txt").exists()
    result = recovery.run(snaps, "rollback", checkpoint + " --apply")
    assert "applied to 3 file(s)" in result
    backup = result.split()[-1].removesuffix(".")
    assert backup in recovery.run(snaps, "checkpoint", "--list")
    assert (folder / "report.txt").read_bytes() == b"first\r\n"
    assert not (folder / "new.bin").exists()
    assert (folder / "ignored.dat").read_bytes() == b"keep"
    assert (directory / "transcript.json").read_bytes() == session_bytes
    assert not snaps.entries()  # manual checkpoints are not /undo entries
    assert "3 file(s)" in recovery.run(snaps, "rollback", backup)
    assert "applied to 3" in recovery.run(snaps, "rollback", backup + " --apply")
    assert (folder / "report.txt").read_bytes() == b"second\r\n"
    assert (folder / "new.bin").read_bytes() == b"\0\x01"
    assert not (folder / "gone.txt").exists()


@pytest.mark.parametrize("obstruction", ["directory", "large", "ignored"])
def test_rollback_preserves_paths_the_snapshot_cannot_represent(workspace, obstruction):
    folder, _, snaps = workspace
    path = folder / "target"
    path.write_bytes(b"saved\n")
    restore = recovery.Recovery(snaps)
    key, _ = restore.checkpoint("")
    if obstruction == "directory":
        path.unlink()
        path.mkdir()
        path = path / "private"
    elif obstruction == "ignored":
        (folder / ".gitignore").write_bytes(b"target\n")
    content = b"z" * (MAX_FILE_BYTES + 1) if obstruction == "large" else b"preserve"
    path.write_bytes(content)
    with pytest.raises(SnapshotError, match="Unsupported|excluded"):
        restore.preview(key)
    with pytest.raises(SnapshotError, match="Preview first"):
        restore.apply(key)
    assert path.read_bytes() == content


def test_stale_preview_and_corrupt_target_fail_before_any_changes(workspace):
    folder, _, snaps = workspace
    path = folder / "file.txt"
    path.write_bytes(b"first")
    restore = recovery.Recovery(snaps)
    key, _ = restore.checkpoint("")
    path.write_bytes(b"second")
    restore.preview(key)
    path.write_bytes(b"third")
    with pytest.raises(SnapshotError, match="Workspace changed after preview"):
        restore.apply(key)
    assert path.read_bytes() == b"third"
    restore.preview(key)
    (restore.store / "blobs" / recovery._digest(b"first")).write_bytes(b"damaged")
    with pytest.raises(SnapshotError, match="integrity check"):
        restore.apply(key)
    assert path.read_bytes() == b"third"
    manifest = restore.store / "checkpoints" / f"{key}.json"
    manifest.write_bytes(manifest.read_bytes() + b"\n")
    with pytest.raises(SnapshotError, match="manifest.*integrity"):
        restore.preview(key)


def test_interrupted_multi_file_apply_keeps_a_recoverable_backup(workspace, monkeypatch):
    folder, _, snaps = workspace
    paths = [folder / "a.txt", folder / "b.txt"]
    for path in paths:
        path.write_bytes(b"first")
    restore = recovery.Recovery(snaps)
    key, _ = restore.checkpoint("")
    for path in paths:
        path.write_bytes(b"second")
    restore.preview(key)
    replace = recovery._replace

    def fail_second(path, *args, **kwargs):
        if path.name == "b.txt":
            raise OSError("simulated failure")
        replace(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(recovery, "_replace", fail_second)
        with pytest.raises(SnapshotError, match="some files may already have changed"):
            restore.apply(key)
    assert [path.read_bytes() for path in paths] == [b"first", b"second"]
    backup = next(k for k, label in restore.list_checkpoints() if label.startswith("Before rollback"))
    assert "1 file(s)" in restore.preview(backup)
    restore.apply(backup)
    assert all(path.read_bytes() == b"second" for path in paths)


def test_busy_session_refuses_recovery_and_trash(workspace):
    _, directory, snaps = workspace
    with osutil.file_lock(osutil.session_lock_path(directory), dir_mode=0o777):
        assert "working in that session" in recovery.run(snaps, "checkpoint", "")
        with pytest.raises(session.SessionLocked):
            session.trash(directory)
    assert directory.is_dir()
    assert not recovery.Recovery(snaps).list_checkpoints()


def test_snapshot_index_is_atomic_and_cannot_replace_corrupt_history(workspace, monkeypatch):
    folder, _, snaps = workspace
    (folder / "a.txt").write_bytes(b"a")
    first = snaps.checkpoint("first")
    assert first
    old = snaps.index.read_bytes()
    replace = osutil.replace_file

    def fail_index(src, dst):
        if dst == snaps.index:
            raise OSError("simulated interruption before replace")
        replace(src, dst)

    with monkeypatch.context() as patch:
        patch.setattr(osutil, "replace_file", fail_index)
        assert snaps.checkpoint("second") is None
    assert snaps.index.read_bytes() == old
    corrupt = old[:-3]
    snaps.index.write_bytes(corrupt)
    assert snaps.checkpoint("third") is None
    with pytest.raises(SnapshotError, match="index"):
        snaps.undo()
    assert snaps.index.read_bytes() == corrupt


def test_parallel_snapshot_updates_and_drop_do_not_lose_other_entries(workspace):
    folder, directory, first = workspace
    other = Snapshots(directory, folder)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(first.checkpoint, "first")
        b = pool.submit(other.checkpoint, "second")
        ids = {a.result(timeout=60), b.result(timeout=60)}
    assert None not in ids
    assert {e["commit"] for e in first.entries()} == ids
    first.drop(a.result())
    first.drop(a.result())
    assert [e["commit"] for e in other.entries()] == [b.result()]
    with pytest.raises(SnapshotError, match="not found"):
        other.restore_to("0" * 40)


def test_replay_retains_the_whole_interrupted_final_turn_and_ignores_a_torn_record(tmp_path):
    before = [{"kind": "user", "text": "older"}, {"kind": "assistant", "text": "done"}]
    final = [{"kind": "user", "text": "latest"}]
    final += [{"kind": "assistant", "text": f"step {i}"} for i in range(60)]
    final += [{"kind": "user", "queued": True}, {"kind": "assistant", "text": "partial reply"}]
    assert session.replay_window(before + final, 40) == (final, 2)
    assert session.replay_window(final, 40) == (final, 0)
    assert session.replay_window([], 40) == ([], 0)
    log = tmp_path / "log"
    log.mkdir()
    path = log / "journal.jsonl"
    content = b'\n'.join([*(json.dumps(row).encode() for row in final), b'null', b'\xff', b'{"kind":'])
    path.write_bytes(content)
    assert list(session.journal_rows(tmp_path)) == final
    assert path.read_bytes() == content
