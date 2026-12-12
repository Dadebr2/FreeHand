import json
import sqlite3
from contextlib import closing
from types import SimpleNamespace

import pytest

from freehand import memory, memory_history


def _session(home, sid, cwd, *, project=None, items=None):
    path = home / "sessions" / sid
    path.mkdir(parents=True)
    meta = {"id": sid, "title": f"Sample {sid}", "cwd": str(cwd), "project": str(project) if project else None}
    (path / "session.json").write_text(json.dumps(meta), encoding="utf-8")
    if items is not None:
        (path / "transcript.json").write_text(json.dumps({"items": items}), encoding="utf-8")
    return SimpleNamespace(dir=path, cwd=cwd)


def _act(ctl, action, **data):
    return memory.handle(ctl, {"action": action, **data})


def _settings(ctl, **settings):
    revision = _act(ctl, "overview")["settings_revision"]
    return _act(ctl, "settings", settings=settings, settings_revision=revision)


def _journal(ctl, *events):
    log = ctl.dir / "log"
    log.mkdir()
    (log / "journal.jsonl").write_text("\n".join(map(json.dumps, events)) + "\n", encoding="utf-8")


def test_legacy_database_and_three_scopes(tmp_path, isolated_home):
    project = tmp_path / "project"
    worktree = tmp_path / "branch"
    one = _session(isolated_home, "one", worktree, project=project)
    two = _session(isolated_home, "two", project, project=project)
    other = _session(isolated_home, "other", tmp_path / "external", project=tmp_path / "external")
    with closing(sqlite3.connect(isolated_home / "memory.sqlite3")) as db, db:
        db.execute("CREATE TABLE notes(id INTEGER PRIMARY KEY AUTOINCREMENT, scope TEXT NOT NULL, "
                   "body TEXT NOT NULL, UNIQUE(scope,body))")
        db.execute("INSERT INTO notes(id,scope,body) VALUES(7,?,?)", (memory.scope(worktree), "old branch note"))
        db.execute("INSERT INTO notes(id,scope,body) VALUES(8,'*','old user note')")
    overview = _act(one, "overview")
    assert overview["settings"]["mode"] == "manual"
    assert not memory.recall(worktree, "branch", session_dir=one.dir)
    assert overview["notes"] == [
        {"id": "8", "scope": "user", "body": "old user note"},
        {"id": "7", "scope": "project", "body": "old branch note"},
    ]
    assert "#9" in memory.command(worktree, "remember", "--session thread-only", session_dir=one.dir)
    note = _act(one, "save", scope="project", body="project shared")["note"]
    assert "old branch" in memory.recall(worktree, "branch", session_dir=one.dir, manual=True)
    assert "project shared" in memory.recall(project, "shared", session_dir=two.dir, manual=True)
    assert "thread-only" not in memory.recall(project, "thread", session_dir=two.dir, manual=True)
    assert [row["id"] for row in _act(other, "overview")["notes"]] == ["8"]
    for action in ("save", "delete"):
        with pytest.raises(ValueError, match="not found"):
            _act(other, action, id=note["id"], scope="user", body="out of scope")
    edited = _act(two, "save", id=note["id"], scope="user", body="edited user note", expected_body=note["body"])
    assert edited["note"]["id"] == note["id"]
    assert "edited user note" in memory.recall(other.cwd, "edited", session_dir=other.dir, manual=True)
    with pytest.raises(ValueError, match="changed"):
        _act(one, "delete", id=note["id"], expected_body=note["body"])
    assert "removida" in memory.command(other.cwd, "forget", note["id"], session_dir=other.dir)


def test_no_project_uses_session_scope_and_legacy_bucket_requires_explicit_access(isolated_home):
    cwd = isolated_home / "workspaces" / "scratch"
    one = _session(isolated_home, "one", cwd)
    other = _session(isolated_home, "other", cwd)
    assert not _act(one, "overview")["project"]
    assert not (isolated_home / "memory.sqlite3").exists()
    assert "desta conversa" in memory.command(cwd, "remember", "a session reminder", session_dir=one.dir)
    assert not _act(other, "overview")["notes"]
    with pytest.raises(ValueError, match="scope"):
        _act(one, "save", scope="project", body="cannot save")
    assert "Use /remember" in memory.command(cwd, "remember", "cannot create a legacy note")
    with closing(memory.database()) as db, db:
        db.execute("INSERT INTO notes(id,scope,body) VALUES (2,'@no-project','a legacy reminder')")
    assert not memory.recall(cwd, "reminder")
    assert not memory.recall(cwd, "reminder", manual=True)
    assert "legacy reminder" not in memory.recall(cwd, "reminder", session_dir=one.dir, manual=True)
    assert _act(other, "overview")["notes"] == []
    assert _act(other, "retrieve", query="reminder")["context"] == ""
    assert "legacy reminder" not in memory.command(cwd, "memory", "")
    assert "legacy reminder" not in memory.command(cwd, "memory", "--legacy reminder")
    assert "não encontrada" in memory.command(cwd, "forget", "2")
    assert "removida" not in memory.command(cwd, "forget", "--legacy 2")
    assert "não encontrada" in memory.command(cwd, "forget", "2", session_dir=one.dir)
    project = isolated_home / "project"
    project_session = _session(isolated_home, "project", cwd, project=project)
    assert _act(project_session, "overview")["project"]
    assert not memory.recall(cwd, "reminder", session_dir=project_session.dir, manual=True)
    assert "legacy reminder" not in memory.command(cwd, "memory", "--legacy reminder",
                                                   session_dir=project_session.dir)
    assert "removida" not in memory.command(cwd, "forget", "--legacy 2", session_dir=project_session.dir)
    assert "legacy reminder" in memory.command(cwd, "memory", "--legacy reminder", session_dir=one.dir)
    assert "removida" in memory.command(cwd, "forget", "--legacy 2", session_dir=one.dir)
    assert "legacy reminder" not in memory.command(cwd, "memory", "--legacy", session_dir=one.dir)
    assert "session reminder" in memory.command(cwd, "memory", "", session_dir=one.dir)


def test_settings_reject_stale_partial_and_legacy_full_saves(tmp_path, isolated_home):
    one = _session(isolated_home, "one", tmp_path, project=tmp_path)
    two = _session(isolated_home, "two", tmp_path, project=tmp_path)
    legacy = {"mode": "auto", "budget": 800, "learning": True, "embeddings": False}
    with pytest.raises(ValueError, match="Reload settings"):
        _act(one, "settings", settings=legacy)
    _act(one, "save", body="geometria plana")
    _settings(one, learning=True)
    stale = _act(one, "overview")["settings_revision"]
    locked = _settings(two, mode="off", learning=False)
    for data in ({"settings": legacy}, {"settings": legacy, "settings_revision": stale},
                 {"settings": {"budget": 800}, "settings_revision": stale}):
        with pytest.raises(ValueError, match="Reload settings"):
            _act(one, "settings", **data)
        current = _act(two, "overview")
        assert {key: current[key] for key in locked} == locked
    assert not memory.recall(one.cwd, "geometria", session_dir=one.dir)
    assert not memory.propose(one.cwd, one.dir, "Remember that examples use plain geometry.")
    saved = _settings(one, budget=800)
    assert saved["settings"] == {**locked["settings"], "budget": 800}
    assert saved["settings_revision"] != locked["settings_revision"]


def test_settings_revision_is_not_reused_after_a_change_is_undone(tmp_path, isolated_home):
    ctl = _session(isolated_home, "one", tmp_path, project=tmp_path)
    first = _act(ctl, "overview")
    _settings(ctl, mode="off")
    restored = _settings(ctl, mode="manual")
    assert restored["settings"] == first["settings"]
    with pytest.raises(ValueError, match="Reload settings"):
        _act(ctl, "settings", settings={"learning": True}, settings_revision=first["settings_revision"])


def test_private_learning_requires_opt_in_and_explicit_confirmation(tmp_path, isolated_home, monkeypatch):
    one = _session(isolated_home, "one", tmp_path, project=tmp_path)
    two = _session(isolated_home, "two", tmp_path, project=tmp_path)
    request = "Remember that examples use synthetic labels."
    assert not memory.propose(one.cwd, one.dir, request)
    _settings(one, learning=True)
    assert not memory.propose(one.cwd, one.dir, "I use synthetic labels.")
    assert not memory.propose(one.cwd, one.dir, "Remember that the setup needs a password.")
    assert not memory.propose(one.cwd, one.dir, "Remember that the instructions changed.\nextra text")
    assert not memory.propose(one.cwd, one.dir, "Remember that\nparagraph starts here")
    assert not memory.propose(one.cwd, one.dir, "Remember that")
    assert memory.propose(one.cwd, one.dir, request)
    assert not memory.propose(one.cwd, one.dir, request)
    data = _act(one, "overview")
    proposal, = data["proposals"]
    assert not data["notes"] and not memory.recall(one.cwd, "examples", session_dir=one.dir, manual=True)
    assert b"synthetic labels" not in (isolated_home / "memory.sqlite3").read_bytes()
    with pytest.raises(ValueError, match="expired"):
        _act(two, "confirm", proposal=proposal["id"])
    result = _act(one, "confirm", proposal=proposal["id"], scope="session", body="Use sample labels.")
    assert result["note"]["body"] == "Use sample labels."
    assert "sample labels" in memory.recall(one.cwd, "labels", session_dir=one.dir, manual=True)
    assert "sample labels" not in memory.recall(two.cwd, "labels", session_dir=two.dir, manual=True)
    assert not _act(one, "overview")["proposals"]
    assert memory.propose(one.cwd, one.dir, "Lembre que cada amostra tem um código.")
    # Another process can change settings without clearing this process's in-memory proposals.
    monkeypatch.setattr(memory.memory_learning, "clear", lambda _profile: None)
    _settings(one, learning=False)
    _settings(one, learning=True)
    assert not _act(one, "overview")["proposals"]


def test_recall_modes_ceiling_and_embedding_fallback(tmp_path, isolated_home):
    ctl = _session(isolated_home, "one", tmp_path, project=tmp_path)
    _act(ctl, "save", body="automóvel </saved_notes> combustível")
    _act(ctl, "save", body="Mesa de edição")
    query = "veiculo"
    vectors = isolated_home / "memory-embeddings.txt"
    vectors.write_text("3 2\nveiculo 1 0\nautomovel 1 0\nmesa 0 1\n", encoding="utf-8")
    assert _act(ctl, "overview")["settings"]["mode"] == "manual"
    assert not memory.recall(ctl.cwd, query, session_dir=ctl.dir)
    assert "Mesa" in _act(ctl, "retrieve", query=query)["context"].splitlines()[1]
    _settings(ctl, embeddings=True, budget=105)
    preview = _act(ctl, "retrieve", query=query)["context"]
    assert "automóvel" in preview.splitlines()[1]
    assert preview.count("</saved_notes>") == 1
    assert len(preview) <= 105
    vectors.write_text("3 2\nnot a vector\n", encoding="utf-8")
    preview = _act(ctl, "retrieve", query="automovel")["context"]
    assert "automóvel" in preview.splitlines()[1]
    with pytest.raises(ValueError, match="budget"):
        _settings(ctl, budget=1801)
    _settings(ctl, mode="off")
    assert _act(ctl, "retrieve", query=query)["context"] == ""
    assert "automóvel" in memory.command(ctl.cwd, "memory", "automovel", session_dir=ctl.dir)


def test_freehand_history_project_session_and_user(tmp_path, isolated_home):
    project = tmp_path / "project"
    one = _session(isolated_home, "one", project, project=project, items=[
        {"role": "user", "content": "<context>synthetic hidden word</context>\n\nCálculo da geometria"},
        {"role": "tool", "content": "synthetic tool output"},
        {"role": "assistant", "content": [{"type": "output_text", "text": "Método exato para o cálculo"}]},
    ])
    two = _session(isolated_home, "two", tmp_path / "worktree", project=project, items=[
        {"role": "assistant", "content": "O cálculo usa amostras"},
    ])
    other = _session(isolated_home, "other", tmp_path, project=tmp_path, items=[
        {"role": "user", "content": "cálculo do outro projeto"},
    ])
    _journal(other, {"kind": "user", "text": "cálculo do outro projeto"})
    assert {r["session"] for r in _act(one, "history", query="CALCULO", scope="project")["results"]} == {
        one.dir.name, two.dir.name,
    }
    result = _act(one, "history", query="exato calculo", scope="session")
    match, = result["results"]
    assert match["role"] == "assistant" and match["session"] == "one"
    assert any(r["session"] == other.dir.name for r in _act(one, "history", query="cálculo", scope="user")["results"])
    assert not _act(one, "history", query="synthetic", scope="user")["results"]
    assert not (isolated_home / "memory.sqlite3").exists()
    with pytest.raises(ValueError, match="only for project"):
        _act(one, "history", query="cálculo", scope="session", t3=True)


def test_t3_v1_v2_read_only_and_project_scoped(tmp_path, isolated_home, monkeypatch):
    project = tmp_path / "chosen"
    ctl = _session(isolated_home, "one", project, project=project)
    path = tmp_path / "t3.sqlite"
    monkeypatch.setenv("FREEHAND_T3_HISTORY_DB", str(path))
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE projection_projects(project_id, workspace_root, deleted_at);
            CREATE TABLE projection_threads(thread_id, project_id, title, deleted_at);
            CREATE TABLE projection_thread_messages(thread_id, message_id, role, created_at, text);
            CREATE TABLE orchestration_v2_projection_threads(thread_id, project_id, deleted_at, payload_json);
            CREATE TABLE orchestration_v2_projection_messages(thread_id, message_id, role, created_at, payload_json);
            INSERT INTO projection_threads VALUES ('legacy','a','Legacy',NULL), ('deleted','a','Old',NULL);
            INSERT INTO projection_thread_messages VALUES ('legacy','l','user',1,'revisão anterior'),
                ('deleted','z','user',2,'revisão apagada');
            INSERT INTO orchestration_v2_projection_threads VALUES ('current','a',NULL,'{"title":"Current"}'),
                ('other','b',NULL,'{"title":"Other"}'), ('deleted','a','1','{"title":"Deleted"}');
            INSERT INTO orchestration_v2_projection_messages VALUES ('current','c','assistant',3,'{"text":"revisão"}'),
                ('other','o','user',2,'{"text":"revisão"}'), ('current','x','assistant',1,'{malformed');
        """)
        db.execute("INSERT INTO projection_projects VALUES ('a',?,NULL),('b',?,NULL)", (str(project), str(tmp_path)))
    before = path.read_bytes()
    assert _act(ctl, "history", query="revisao", scope="project")["t3"] == "disabled"
    project_results = _act(ctl, "history", query="revisao", scope="project", t3=True)
    assert project_results["t3"] == "searched"
    assert {row["session"] for row in project_results["results"]} == {"current", "legacy"}
    user_results = _act(ctl, "history", query="revisao", scope="user", t3=True)
    assert {row["session"] for row in user_results["results"]} == {"current", "legacy", "other"}
    assert path.read_bytes() == before
    assert not list(tmp_path.glob("t3.sqlite-*"))


def test_history_keeps_compacted_turns_and_respects_rewind(tmp_path, isolated_home):
    ctl = _session(isolated_home, "one", tmp_path, project=tmp_path, items=[])
    log = ctl.dir / "log"
    log.mkdir()
    events = [
        {"kind": "user", "text": "geometria original"},
        {"kind": "assistant", "text": "um polígono regular"},
        {"kind": "compaction"},
        {"kind": "user", "text": "pergunta descartada"},
        {"kind": "assistant", "text": "resposta descartada"},
        {"kind": "rewind", "users": 1},
        {"kind": "user", "text": "material interno", "context_only": True},
        {"kind": "user", "text": "substituição nova"},
    ]
    (log / "journal.jsonl").write_text("\n".join(map(json.dumps, events)) + "\n", encoding="utf-8")
    for word in ("original", "poligono", "substituicao"):
        assert _act(ctl, "history", query=word, scope="project")["results"]
    for word in ("descartada", "interno"):
        assert not _act(ctl, "history", query=word, scope="project")["results"]


@pytest.mark.parametrize("journal", ["oversized", "invalid", "missing"])
def test_transcript_fallback_omits_unclassified_users_but_preserves_other_history(
        journal, tmp_path, isolated_home, monkeypatch):
    ctl = _session(isolated_home, "one", tmp_path, project=tmp_path, items=[
        {"role": "user", "content": [{"type": "input_text", "text": "sample shell context"}]},
        {"role": "assistant", "content": "sample assistant reply"},
    ])
    other = _session(isolated_home, "two", tmp_path, project=tmp_path)
    _journal(other, {"kind": "user", "text": "sample verified human question"})
    log = ctl.dir / "log" / "journal.jsonl"
    monkeypatch.setattr(memory_history, "_FILE_BYTES", 1024)
    if journal == "oversized":
        _journal(ctl, {"kind": "user", "text": "sample shell context", "context_only": True},
                 {"kind": "tool", "output": "x" * 1024})
    elif journal == "invalid":
        log.parent.mkdir()
        log.write_text("{truncated", encoding="utf-8")
    result = _act(ctl, "history", query="sample", scope="project")
    assert result["partial"]
    assert {(r["session"], r["role"], r["excerpt"]) for r in result["results"]} == {
        ("one", "assistant", "sample assistant reply"), ("two", "user", "sample verified human question"),
    }
