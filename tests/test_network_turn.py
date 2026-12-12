from types import SimpleNamespace

import pytest

from freehand.control import Controller
from freehand.snapshots import Snapshots


def test_network_answer_does_not_claim_external_edits(tmp_path, monkeypatch):
    root = tmp_path / "work"
    root.mkdir()
    folder = tmp_path / "session"
    folder.mkdir()
    snaps = Snapshots(folder, root)
    snaps.network = True
    path = root / "example"
    path.write_bytes(b"old")
    start = snaps.checkpoint("question")
    assert start
    path.write_bytes(b"external")
    calls = []
    ctl = SimpleNamespace(snaps=snaps, stopping=False, emit=calls.append)
    monkeypatch.setattr(snaps, "diff", lambda *a, **k: pytest.fail("unexpected second scan"))
    Controller.report_changes(ctl, start, text_only=True)
    assert snaps.entries()[-1]["end"] == start
    assert not calls and path.read_bytes() == b"external"


def test_known_layout_uses_native_directly(tmp_path, monkeypatch):
    from freehand import network_snapshots as network

    db = tmp_path / "store"
    root = tmp_path / "work"
    db.mkdir()
    root.mkdir()
    store = Snapshots(db, root)
    store.network = True
    nested = root / "project"
    nested.mkdir()
    (nested / ".gitattributes").touch()
    assert store.checkpoint("layout"), store.disabled
    monkeypatch.setattr(network, "_scan", lambda *a, **k: pytest.fail("redundant scan"))
    assert store.checkpoint("layout"), store.disabled
    (root / ".git").mkdir()
    (nested / ".gitattributes").unlink()
    assert store.checkpoint("layout"), store.disabled
