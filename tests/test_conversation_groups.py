import json
from types import SimpleNamespace

import pytest

from freehand import conversation_groups as groups


@pytest.fixture
def board(tmp_path, monkeypatch):
    monkeypatch.setenv("FREEHAND_HOME", str(tmp_path))
    monkeypatch.setattr(groups.session, "sessions_dir", lambda: tmp_path)
    monkeypatch.setattr(groups.workbench_state.auth, "home", lambda: tmp_path)
    monkeypatch.setattr(groups.export, "timeline", lambda folder: [{"ts": 5, "kind": "assistant",
                                                                  "text": "Private prelude.\nResult 42."}])
    hub = SimpleNamespace(row=lambda info: {"id": info["id"], "title": info["id"]})
    for sid, project in [("a", "project"), ("b", "project"), ("c", "other"), ("d", None)]:
        folder = tmp_path / sid
        folder.mkdir()
        meta = dict(id=sid, interactive=True, cwd=project or "scratch", project=project, title=sid, created=1)
        (folder / "session.json").write_text(json.dumps(meta))
    state = {}

    def run(action, **params):
        data = {"action": action, "revision": state.get("revision", 0), "id": state.get("id"), **params}
        result = groups.handle(hub, data)
        if "revision" in result:
            state.update(revision=result["revision"], id=result["groups"][0]["id"] if result["groups"] else None)
        return result

    run("create", name="Delivery", sid="a")
    for sid in "bcd":
        run("add", sid=sid)
    return run


def test_group_members_tasks_and_revision(board):
    board("assign", sid="a", task="Verify", needs="b", status="open")
    with pytest.raises(ValueError):
        board("assign", sid="b", task="Code", needs="a", status="open")
    with pytest.raises(ValueError):
        board("delete", revision=0)
    with pytest.raises(ValueError):
        board("add", sid="../a")
    board("lead", sid="b")
    row = board("list")["groups"][0]
    assert row["lead"] == "b" and row["members"][0]["task"] == "Verify"
    board("rename", name="Final")
    row = board("remove", sid="b")["groups"][0]
    assert row["name"] == "Final" and row["lead"] == "a"
    assert row["members"][0]["status"] == "waiting"
    assert board("delete")["groups"] == []
    assert groups.lookup("a")


def test_group_explicit_transfer_and_stale_links(board, tmp_path, monkeypatch):
    for target in ("a", "c", "d"):
        with pytest.raises(ValueError):
            board("source", sid="a", target=target)
    ref = board("source", sid="a", target="b")["ref"]
    with pytest.raises(ValueError):
        board("publish", sid="a", target="b", ref=ref, snippet="Other")
    params = dict(sid="a", target="b", ref=ref, snippet="Result 42.")
    row = board("publish", **params)["groups"][0]
    assert "prelude" not in json.dumps(row) and "Result" not in json.dumps(row)
    first = row["deliveries"][0]["id"]
    assert board("preview", sid="b", selected=[first]) == {"items": ["Result 42."]}
    with pytest.raises(ValueError):
        board("preview", sid="c", selected=[first])
    latest = board("publish", **params)["groups"][0]["deliveries"][-1]["id"]
    with pytest.raises(ValueError):
        board("preview", sid="b", selected=[first])
    monkeypatch.setattr(groups.export, "timeline", lambda folder: [])
    with pytest.raises(ValueError):
        board("preview", sid="b", selected=[latest])
    (tmp_path / "a" / "session.json").unlink()
    assert board("list")["groups"][0]["members"][0]["missing"]
    with pytest.raises(ValueError):
        board("source", sid="a", target="b")
    assert board("remove", sid="a")["groups"][0]["deliveries"] == []
