"""Private extension workflows with a synthetic catalog and a disposable profile."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from freehand import extensions, session, usercommands


@pytest.fixture
def call():
    ctl = SimpleNamespace(agent=SimpleNamespace(cfg={"context_window": 10000}))
    return lambda action, **data: extensions.handle(ctl, {"action": action, **data})


def markdown(name="fixture", body="Review the example."):
    return f"---\nname: {name}\ndescription: Synthetic example\n---\n\n{body}\n"


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


@pytest.fixture
def bundle(tmp_path):
    root = tmp_path / "installed bundle" / "1.0"
    manifest = {"name": "fixture-plugin", "skills": "./library/", "hooks": "./hooks.json", "mcpServers": "./mcp.json"}
    write(root / ".codex-plugin" / "plugin.json", json.dumps(manifest))
    write(root / "hooks.json", "inert fixture")
    write(root / "mcp.json", "inert fixture")
    write(root / "library" / "fixture" / "SKILL.md", markdown("original", "See references/notes.md."))
    write(root / "library" / "fixture" / "references" / "notes.md", "Local reference")
    write(root / "library" / "fixture" / "references" / "old.txt", "Removed later")
    write(root / "library" / "fixture" / "references" / "blocked.py", "synthetic omitted script")
    write(root / "library" / "fixture" / "assets" / "settings.txt", "synthetic omitted settings")
    write(root / "library" / "fixture" / "scripts" / "script.sh", "synthetic omitted script")
    write(root / "library" / "another" / "SKILL.md", markdown("another"))
    return root


def view(call, data, path):
    return call("preview_asset", source=data["source"], skill=data["skill"], path=path)


def install(call, bundle, *paths):
    data = {"source": str(bundle), "alias": "imported", "skill": "fixture"}
    attachments = {path: view(call, data, path)["sha256"] for path in paths}
    request = {**data, "attachments": attachments}
    preview = call("preview_import", mode="install", **request)
    call("install", preview=preview["preview"], **request)
    return data


def test_private_editor_requires_preview_keeps_default_explicit(call, isolated_home, tmp_path):
    data = {"alias": "fixture", "revision": "", "content": markdown(), "lang": "pt-BR"}
    preview = call("preview", **data)
    assert not isolated_home.exists()
    assert preview["impact"]["after"]["file_tokens"] > 10
    assert preview["impact"]["context_delta"] == 0
    assert preview["impact"]["context_window"] == 10000
    with pytest.raises(extensions.ExtensionError, match="mudança desde a prévia"):
        call("save", **data)
    result = call("save", **data, preview=preview["preview"])
    target = isolated_home / "skills" / "fixture" / "SKILL.md"
    assert "disable-model-invocation: true" in target.read_text(encoding="utf-8")
    assert "fixture" not in session.context_block(tmp_path, project=False, mcp_names=[])
    assert str(target) in usercommands.expand(tmp_path, "/fixture argument", project=False)
    loaded = call("read", alias="fixture")
    assert loaded["revision"] == result["revision"]
    data.update(revision=loaded["revision"], content=loaded["content"], discoverable=True)
    preview = call("preview", **data)
    assert preview["impact"]["context_delta"] > 0
    call("save", **data, preview=preview["preview"])
    assert "Synthetic example" in session.context_block(tmp_path, project=False, mcp_names=[])
    assert len(call("list")["skills"]) == 1


def test_editor_rejects_stale_draft_and_concurrent_file_changes(call, isolated_home):
    target = write(isolated_home / "skills" / "fixture" / "SKILL.md", markdown())
    revision = call("read", alias="fixture")["revision"]
    request = {"alias": "fixture", "revision": revision, "content": markdown(body="My draft.")}
    preview = call("preview", **request)
    with pytest.raises(extensions.ExtensionError, match="since the preview"):
        call("save", **{**request, "discoverable": True}, preview=preview["preview"])
    latest = markdown(body="Parallel editor's draft.")
    write(target, latest)
    with pytest.raises(extensions.ExtensionError, match="since the preview"):
        call("save", **request, preview=preview["preview"])
    assert target.read_text(encoding="utf-8") == latest


def test_editor_keeps_unrelated_frontmatter_and_enforces_explicit_only(call):
    text = markdown().replace("description:", "metadata: retained\ndisable-model-invocation: false\ndescription:")
    result = call("preview", alias="fixture", revision="", content=text)
    assert "metadata: retained" in result["content"]
    assert result["content"].count("disable-model-invocation:") == 1
    assert result["impact"]["after"]["context_tokens"] == 0
    with pytest.raises(extensions.ExtensionError):
        call("preview", alias="fixture", revision="", content=text.replace("retained", "retained\u2028---"))


def test_inspect_is_read_only_and_install_copies_only_the_opted_in_skill(call, isolated_home, bundle, tmp_path):
    manifest = bundle / ".codex-plugin" / "plugin.json"
    result = call("inspect", source=str(manifest))
    assert result == {"plugin": "fixture-plugin", "skills": [{"id": "another", "alias": "another"},
                                                             {"id": "fixture", "alias": "fixture"}]}
    assert not isolated_home.exists()
    data = {"source": str(manifest), "alias": "imported", "skill": "fixture"}
    preview = call("preview_import", mode="install", **data)
    assert not isolated_home.exists()
    assert str(bundle) not in json.dumps(preview)
    assert "See references/notes.md." in preview["content"]
    assert preview["impact"]["after"]["context_tokens"] == 0
    assert {row["path"] for row in preview["assets"]} == {"references/notes.md", "references/old.txt"}
    assert all(not row["selected"] and "content" not in row for row in preview["assets"])
    assert "Local reference" not in json.dumps(preview)
    with pytest.raises(extensions.ExtensionError, match="since the preview"):
        call("install", **data)
    call("install", preview=preview["preview"], **data)
    root = isolated_home / "skills"
    assert {path.name for path in root.iterdir()} == {"imported"}
    assert {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()} == {
        "imported/SKILL.md", "imported/.freehand-extension.json",
    }
    assert "imported" not in session.context_block(tmp_path, project=False, mcp_names=[])
    assert usercommands.expand(tmp_path, "/imported", project=False)


def test_opt_in_is_bound_to_the_reviewed_bytes_and_selection(call, isolated_home, bundle):
    data = {"source": str(bundle), "alias": "imported", "skill": "fixture"}
    source = bundle / "library" / "fixture" / "references" / "notes.md"
    raw = b"\xef\xbb\xbfLocal <reference>\r\n"
    source.write_bytes(raw)
    for path in ("SKILL.md", "../SKILL.md", "references/blocked.py", "assets/settings.txt"):
        with pytest.raises(extensions.ExtensionError):
            view(call, data, path)
    file = view(call, data, "references/notes.md")
    assert file == {"path": "references/notes.md", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                    "content": "Local <reference>\n"}
    assert not isolated_home.exists()
    attachments = {file["path"]: file["sha256"]}
    reviewed = call("preview_import", mode="install", attachments=attachments, **data)
    assert [row["path"] for row in reviewed["assets"] if row["selected"]] == [file["path"]]
    with pytest.raises(extensions.ExtensionError, match="since the preview"):
        call("install", preview=reviewed["preview"], **data)
    candidate = view(call, data, "references/old.txt")
    with pytest.raises(extensions.ExtensionError, match="since the preview"):
        call("install", preview=reviewed["preview"], **data,
             attachments={**attachments, candidate["path"]: candidate["sha256"]})
    source.write_bytes(raw.replace(b"\r\n", b"\n"))  # Same rendered text, different raw bytes.
    with pytest.raises(extensions.ExtensionError, match="since the preview"):
        call("preview_import", mode="install", attachments=attachments, **data)
    with pytest.raises(extensions.ExtensionError, match="since the preview"):
        call("install", preview=reviewed["preview"], attachments=attachments, **data)
    assert not isolated_home.exists()
    source.write_bytes(raw)
    call("install", preview=reviewed["preview"], attachments=attachments, **data)
    target = isolated_home / "skills" / "imported" / "references"
    assert {p.name for p in target.iterdir()} == {"notes.md"}
    assert (target / "notes.md").read_bytes() == raw


def test_sync_updates_only_reviewed_assets_and_keeps_recovery(call, isolated_home, bundle):
    data = install(call, bundle, "references/notes.md", "references/old.txt")
    new = bundle.parent / "2.0"
    write(new / ".codex-plugin" / "plugin.json", json.dumps({"name": "fixture-plugin"}))
    source = write(new / "skills" / "fixture" / "SKILL.md", markdown(body="Updated documentation."))
    notes = write(source.parent / "references" / "notes.md", "Updated reference")
    write(source.parent / "references" / "new.txt", "New reference")
    write(source.parent / "references" / "extra.txt", "Never copied")
    data["source"] = str(new)
    target = isolated_home / "skills" / "imported"
    default = call("preview_import", mode="sync", **data)
    assert default["removed"] == []
    assert not any(row["selected"] for row in default["assets"])
    assert {row["path"]: row["change"] for row in default["assets"]} == {
        "references/extra.txt": None, "references/new.txt": None,
        "references/notes.md": "keep", "references/old.txt": "keep",
    }
    call("sync", preview=default["preview"], **data)
    assert (target / "references" / "notes.md").read_text(encoding="utf-8") == "Local reference"
    assert {p.name for p in (target / "references").iterdir()} == {"notes.md", "old.txt"}
    attachments = {path: view(call, data, path)["sha256"] for path in ("references/notes.md", "references/new.txt")}
    preview = call("preview_import", mode="sync", attachments=attachments, **data)
    assert {row["path"]: row["change"] for row in preview["assets"] if row["selected"]} == {
        "references/new.txt": "add", "references/notes.md": "update",
    }
    write(notes, "Changed again after preview")
    with pytest.raises(extensions.ExtensionError, match="since the preview"):
        call("sync", preview=preview["preview"], attachments=attachments, **data)
    assert (target / "references" / "notes.md").read_text(encoding="utf-8") == "Local reference"
    attachments["references/notes.md"] = view(call, data, "references/notes.md")["sha256"]
    preview = call("preview_import", mode="sync", attachments=attachments, **data)
    result = call("sync", preview=preview["preview"], attachments=attachments, **data)
    assert result["changed"]
    assert (target / "references" / "notes.md").read_text(encoding="utf-8") == "Changed again after preview"
    assert {p.name for p in (target / "references").iterdir()} == {"notes.md", "old.txt", "new.txt"}
    assert (target / "references" / "old.txt").read_text(encoding="utf-8") == "Removed later"
    backup = isolated_home / "extensions-recovery" / result["recovery"] / "imported"
    assert (backup / "references" / "notes.md").read_text(encoding="utf-8") == "Local reference"
    assert not (backup / "references" / "new.txt").exists()
    stable = call("preview_import", mode="sync", attachments=attachments, **data)
    assert not stable["changed"]
    with pytest.raises(extensions.ExtensionError, match="since the preview"):
        call("sync", preview=stable["preview"], **data)  # Same destination bytes, different selection.
    assert call("sync", preview=stable["preview"], attachments=attachments, **data)["recovery"] is None


@pytest.mark.parametrize("change", ["skill", "asset", "added", "removed", "directory"])
def test_sync_never_discards_local_changes(call, isolated_home, bundle, change):
    data = install(call, bundle, "references/notes.md")
    preview = call("preview_import", mode="sync", **data)
    folder = isolated_home / "skills" / "imported"
    target = folder / "references" / "notes.md"
    if change == "skill":
        write(folder / "SKILL.md", markdown("imported", "Custom local edit"))
    elif change == "asset":
        write(target, "Custom edit")
    elif change == "added":
        write(folder / "extra.txt", "Keep this")
    elif change == "removed":
        target.unlink()
    else:
        (folder / "empty").mkdir()
    files = {f.relative_to(folder): f.read_bytes() for f in folder.rglob("*") if f.is_file()}
    with pytest.raises(extensions.ExtensionError, match="Local files differ"):
        call("sync", preview=preview["preview"], **data)
    assert {f.relative_to(folder): f.read_bytes() for f in folder.rglob("*") if f.is_file()} == files
    assert not (isolated_home / "extensions-recovery").exists()


def test_conflicts_private_names_and_untrusted_paths(call, isolated_home, tmp_path, bundle):
    write(isolated_home / "commands" / "taken.md", "Use another name")
    write(isolated_home / "skills" / "legacy" / "SKILL.md", markdown("legacy-name"))
    data = {"source": str(bundle), "skill": "fixture", "mode": "install"}
    for name in ("taken", "legacy-name", "extensions", "review", "rename"):
        with pytest.raises(extensions.ExtensionError, match="already in use"):
            call("preview_import", alias=name, **data)
    for spelling in ("../outside", "NUL", "con", "fixture:stream", "x/../y"):
        with pytest.raises(extensions.ExtensionError):
            call("preview_import", alias=spelling, **data)
    for source in ("../outside", "https://example.invalid/bundle", str(tmp_path / "a" / ".." / "b")):
        with pytest.raises(extensions.ExtensionError, match="unsafe"):
            call("inspect", source=source)
    manifest = bundle / ".codex-plugin" / "plugin.json"
    for declared in ("../outside", "./assets/../../", "C:/test", "assets\\docs", "./config/", "."):
        write(manifest, json.dumps({"name": "fixture-plugin", "skills": declared}))
        with pytest.raises(extensions.ExtensionError, match="unsafe"):
            call("inspect", source=str(manifest))


def test_rejects_reparse_points_in_source_and_private_paths(call, monkeypatch, isolated_home, bundle):
    folder = bundle / "library" / "fixture"
    local = write(isolated_home / "skills" / "local" / "SKILL.md", markdown("local"))
    real_lstat = Path.lstat

    def simulated_reparse(path):
        info = real_lstat(path)
        if path in {folder, local.parent}:
            return SimpleNamespace(st_mode=info.st_mode, st_file_attributes=0x400)
        return info

    monkeypatch.setattr(Path, "lstat", simulated_reparse)
    assert [row["id"] for row in call("inspect", source=str(bundle))["skills"]] == ["another"]
    with pytest.raises(extensions.ExtensionError, match="Linked"):
        call("preview_import", source=str(bundle), skill="fixture", alias="imported", mode="install")
    with pytest.raises(extensions.ExtensionError, match="Linked"):
        call("read", alias="local")


def test_limit_and_acp_use_same_offline_api(call, isolated_home, bundle):
    payload = {"alias": "fixture", "revision": "", "content": markdown(body="x" * extensions.SKILL_LIMIT)}
    with pytest.raises(extensions.ExtensionError) as error:
        call("preview", **payload)
    assert error.value.status == 413
    text = extensions.command(None, f'inspect "{bundle}"')
    assert json.loads(text)["plugin"] == "fixture-plugin"
    assert json.loads(extensions.command(None, "list")) == {"skills": []}
    assert not isolated_home.exists()


def test_sync_rolls_back_if_publishing_new_snapshot_fails(call, isolated_home, bundle, monkeypatch):
    data = install(call, bundle)
    write(bundle / "library" / "fixture" / "SKILL.md", markdown(body="Version two"))
    preview = call("preview_import", mode="sync", **data)
    folder = isolated_home / "skills" / "imported"
    original = (folder / "SKILL.md").read_bytes()
    rename = extensions.os.rename

    def fail_publication(source, target):
        if Path(source).parent.name.startswith(".extensions-stage-"):
            raise OSError("synthetic publication failure")
        return rename(source, target)

    monkeypatch.setattr(extensions.os, "rename", fail_publication)
    with pytest.raises(extensions.ExtensionError, match="Could not access"):
        call("sync", preview=preview["preview"], **data)
    assert (folder / "SKILL.md").read_bytes() == original
    assert len(call("list")["skills"]) == 1
