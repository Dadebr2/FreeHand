import json
import subprocess
import sys

import pytest

from freehand import session, skills_center, usercommands
from freehand.skills_center import SkillsCenter, SkillsCenterError


def skill_at(root, dirname, name, body="Fixture instructions", **extra):
    path = root / dirname / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nname: {name}\ndescription: Fixture skill\n---\n\n{body}\n", encoding="utf-8")
    return {"name": name, "description": "Fixture skill", "path": str(path), "enabled": True, **extra}, path


def test_incremental_import_is_persistent_and_only_explicit(tmp_path, isolated_home):
    origin = tmp_path / "codex"
    first, source = skill_at(origin, "first", "plugin:ação", pluginId="fixture@local")
    second, _ = skill_at(origin, "second", "second")
    disabled, _ = skill_at(origin, "disabled", "disabled", enabled=False)
    catalog = [first, second, disabled]
    discover = lambda: (catalog, 0)
    center = SkillsCenter(isolated_home, discover)
    assert center.list() == {"scanned": False, "errors": 0, "skills": []}
    result = center.apply({"action": "scan"})
    assert [row["name"] for row in result["skills"]] == ["plugin:ação", "second"]
    assert str(source) not in json.dumps(result)
    assert "Fixture instructions" not in center.state.read_text(encoding="utf-8")
    assert not center.root.exists()
    key = result["skills"][0]["id"]
    change = lambda action, **args: center.apply({"action": action, "id": key, **args})
    change("activate", alias="my-alias")
    target = center.root / "my-alias" / "SKILL.md"
    before = target.read_bytes()
    assert list(center.root.glob("*/SKILL.md")) == [target]
    assert str(source) in before.decode()
    assert "my-alias" not in session.context_block(tmp_path, project=False)
    assert str(target) in usercommands.expand(tmp_path, "/my-alias fixture", project=False)

    center = SkillsCenter(isolated_home, discover)
    assert center.list()["skills"][0]["status"] == "active"
    moved, moved_source = skill_at(origin, "upgraded", first["name"], "Updated", pluginId=first["pluginId"])
    catalog[0] = first = moved
    refreshed = center.apply({"action": "scan"})["skills"]
    assert [row["id"] for row in refreshed if row["name"] == first["name"]] == [key]
    assert target.read_bytes() == before
    assert change("sync")["skills"][0]["alias"] == "my-alias"
    assert b"Updated" in target.read_bytes()
    assert str(moved_source) in target.read_text(encoding="utf-8")

    catalog.remove(first)
    row = center.apply({"action": "scan"})["skills"][0]
    assert not row["available"] and row["status"] == "active"
    with pytest.raises(SkillsCenterError, match="no longer available"):
        change("sync")
    assert change("deactivate")["skills"][0]["alias"] == "my-alias"
    assert not target.exists()
    assert usercommands.expand(tmp_path, "/my-alias", project=False) is None
    catalog.append(first)
    center.apply({"action": "scan"})
    change("activate")
    assert target.exists()


def test_existing_aliases_local_migration_and_manual_edits_are_preserved(tmp_path, isolated_home):
    origin = tmp_path / "codex"
    first, _ = skill_at(origin, "one", "reserved-name")
    old, source = skill_at(origin, "old", "legacy")
    local = isolated_home / "skills"
    _, manual = skill_at(local, "workspace-folder", "reserved-name")
    _, migrated = skill_at(local, "legacy-directory", "existing-alias", f"Origem no Codex: {source}. "
                           "Resolva scripts, referências e caminhos relativos a partir da pasta desse arquivo.")
    config = isolated_home / "config.json"
    config.write_bytes(b'{"web_theme":"dark"}')
    before = {path: path.read_bytes() for path in (manual, migrated, config)}
    center = SkillsCenter(isolated_home, lambda: ([first, old], 0), reserved=("settings",))
    legacy, candidate = center.apply({"action": "scan"})["skills"]
    assert (legacy["alias"], legacy["status"]) == ("existing-alias", "local")
    with pytest.raises(SkillsCenterError, match="controlled by a local file"):
        center.apply({"action": "activate", "id": legacy["id"]})
    request = {"action": "activate", "id": candidate["id"]}
    for alias in ("../outside", "con", "reserved-name", "settings"):
        with pytest.raises(SkillsCenterError):
            center.apply({**request, "alias": alias})
    row = center.apply(request)["skills"][1]
    assert row["alias"].startswith("reserved-name-")
    installed = local / row["alias"] / "SKILL.md"
    installed.write_bytes(installed.read_bytes() + b"local changes\n")
    before[installed] = installed.read_bytes()
    assert center.list()["skills"][1]["status"] == "modified"
    for action in ("activate", "sync", "deactivate"):
        with pytest.raises(SkillsCenterError, match="controlled by a local file"):
            center.apply({**request, "action": action})
    assert {path: path.read_bytes() for path in before} == before


def test_scan_uses_stdio_rpc_and_a_neutral_cwd(tmp_path, monkeypatch):
    stub = tmp_path / "fixture.py"
    stub.write_text("""
import json, os, sys
init = json.loads(sys.stdin.readline())
assert init['method'] == 'initialize'
print(json.dumps({'id': init['id'], 'result': {}}), flush=True)
assert json.loads(sys.stdin.readline())['method'] == 'initialized'
request = json.loads(sys.stdin.readline())
assert request['method'] == 'skills/list'
assert request['params'] == {'cwds': [os.getcwd()], 'forceReload': True}
print(json.dumps({'method': 'unrelated-notification'}), flush=True)
print(json.dumps({'id': request['id'], 'result': {'data': [{'skills': [], 'errors': ['fixture']} ]}}), flush=True)
""", encoding="utf-8")
    popen = subprocess.Popen
    monkeypatch.setenv("FREEHAND_CODEX_EXE", sys.executable)

    def fake_codex(command, **kwargs):
        assert command[1:] == ["app-server", "--listen", "stdio://"]
        assert kwargs["cwd"] != str(tmp_path)
        return popen([sys.executable, "-I", str(stub)], **kwargs)

    monkeypatch.setattr(skills_center.subprocess, "Popen", fake_codex)
    assert skills_center.codex_catalog() == ([], 1)


def test_scratch_directory_uses_local_temp_for_windows_network_drive(tmp_path, monkeypatch):
    from freehand.runtime import osutil

    local = tmp_path / "Temp"
    local.mkdir()
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(osutil, "IS_WINDOWS", True)
    monkeypatch.setattr(osutil.tempfile, "gettempdir", lambda: str(tmp_path / "remote"))
    original = osutil.Path.resolve
    monkeypatch.setattr(osutil.Path, "resolve",
                        lambda p: r"\\server\share" if p.name == "remote" else original(p))
    with osutil.scratch_directory("fixture-") as folder:
        assert osutil.Path(folder).parent == local
    assert not osutil.Path(folder).exists()
