"""A snapshot can briefly deny readers while it is atomically replaced on Windows."""
import json
from pathlib import Path

import pytest

from freehand import session


@pytest.mark.parametrize("blocked", ["session.json", "meta.json", "messages.json"])
def test_listing_retries_a_sharing_conflict_without_losing_session_state(monkeypatch, tmp_path, blocked):
    (tmp_path / ".state").mkdir()
    (tmp_path / "session.json").write_text(json.dumps({"title": "First message"}), encoding="utf-8")
    (tmp_path / ".state" / "meta.json").write_text('{"turn": 4}', encoding="utf-8")
    (tmp_path / "messages.json").write_text('[{"time": 123}]', encoding="utf-8")
    original = Path.read_text
    attempts = []

    def read(path, *args, **kwargs):
        if path.name == blocked:
            attempts.append(1)
            if len(attempts) <= 2:
                raise PermissionError("A writer is replacing a file.")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    monkeypatch.setattr(session.osutil, "IS_WINDOWS", True)
    row = session.info(tmp_path)
    assert len(attempts) == 3
    assert row["title"] == "First message" and row["turns"] == 4 and row["asked"] == 123


def test_non_transient_permission_failures_are_still_visible(monkeypatch, tmp_path):
    attempts = []

    def denied(*args, **kwargs):
        attempts.append(1)
        raise PermissionError("Persistently unavailable.")

    monkeypatch.setattr(Path, "read_text", denied)
    monkeypatch.setattr(session.osutil, "IS_WINDOWS", True)
    with pytest.raises(PermissionError):
        session.info(tmp_path)
    assert 1 < len(attempts) <= 6
