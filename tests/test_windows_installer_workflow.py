"""Exercise the real publishing step with a fake GitHub API."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
from textwrap import dedent
from urllib.parse import parse_qs, urlsplit

import pytest

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
WORKFLOW = (WORKFLOWS / "windows-installer.yml").read_text(encoding="utf-8")
REPO = "repos/Dadebr2/FreeHand"
VERSION = "0.2.1"
TAG = f"v{VERSION}"
REF = f"refs/tags/{TAG}"
COMMIT = "a" * 40
DRAFT = f"{REPO}/releases/123"
INSTALLER = f"Freehand-Setup-{VERSION}.exe"
FILES = (INSTALLER, f"{INSTALLER}.blockmap", "latest.yml", "SHA256SUMS.txt")


def test_installer_acceptance_precedes_upload():
    build = WORKFLOW.split("\n  publish:\n")[0]
    install = build.index("Start-Process -FilePath $setup.Path")
    assert "runner.environment" in build[:install] and "github-hosted" in build[:install]
    assert build.index("verify-windows dist") < install
    checks = build.index("windows_acceptance.py $installed")
    assert install < build.index("Installed file mismatch") < build.index("Unexpected shortcut target") < checks
    assert checks < build.index("actions/upload-artifact")


def test_publication_uses_only_the_fork_push_artifact():
    build, publish = WORKFLOW.split("\n  publish:\n")
    assert "  push:\n    branches: [windows-native]\n  workflow_dispatch:\n" in build
    assert "pull_request" not in WORKFLOW
    assert "vars.FREEHAND_PUBLISH_PREVIEWS == 'true'" in publish
    assert "ref: ${{ github.sha }}" in build and "RELEASE_COMMIT: ${{ github.sha }}" in publish
    assert "verify-windows dist" in build and "--publish never" in build
    assert "contents: read" in build and "contents: write" not in build and "GH_TOKEN" not in build
    assert "needs: build" in publish and "contents: write" in publish and "actions/checkout" not in publish
    for guard in ("github.repository == 'Dadebr2/FreeHand'", "github.ref == 'refs/heads/windows-native'",
                  "github.event_name == 'push'", "!github.event.deleted"):
        assert guard in publish
    assert "name: ${{ needs.build.outputs.artifact }}" in publish
    group = re.search(r"(?m)^  group: (\S+)$", (WORKFLOWS / "desktop-release.yml").read_text()).group(1)
    assert f"group: {group}" in publish and "cancel-in-progress: false" in publish


@pytest.fixture
def publisher(monkeypatch, tmp_path):
    def digest(name):
        return hashlib.sha256((tmp_path / name).read_bytes()).hexdigest()

    for name in FILES[:-1]:
        (tmp_path / name).write_bytes(name.encode())
    (tmp_path / FILES[-1]).write_text("".join(f"{digest(name)}  {name}\n" for name in FILES[:-1]), encoding="ascii")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GH_REPO", REPO.removeprefix("repos/"))
    monkeypatch.setenv("VERSION", VERSION)
    monkeypatch.setenv("RELEASE_COMMIT", COMMIT)
    script = re.search(r"(?ms)^ {10}python3 - <<'PY'\n(.*?)^ {10}PY$", WORKFLOW).group(1)
    code = compile(dedent(script), "windows-installer.yml:publish", "exec")

    def run(case="new"):
        writes, assets = [], []

        def fake_gh(args, *, text):
            assert text and args[:2] == ["gh", "api"]
            if args[2] != "--method":
                if args[2:5] == ["--paginate", f"{REPO}/releases?per_page=100", "--jq"]:
                    if case == "read":
                        raise subprocess.CalledProcessError(1, args)
                    return TAG if case == "release" else f"{TAG}0\n"
                if args[2] == f"{REPO}/git/matching-refs/tags/{TAG}":
                    return REF if case == "tag" else f"{REF}0\n"
                if args[2] == DRAFT:
                    return json.dumps(dict(tag_name=TAG, draft=True, prerelease=True, assets=assets))
                assert args[2] == f"{REPO}/git/ref/tags/{TAG}"
                return "b" * 40 if case == "moved" else COMMIT

            method, endpoint, *fields = args[3:]
            writes.append((method, endpoint))
            if endpoint == f"{REPO}/git/refs":
                assert method == "POST" and {f"ref={REF}", f"sha={COMMIT}"} <= set(fields)
                if case == "race":
                    raise subprocess.CalledProcessError(1, args)
                return "{}"
            if endpoint == f"{REPO}/releases":
                assert method == "POST" and {f"tag_name={TAG}", f"target_commitish={COMMIT}"} <= set(fields)
                assert {"draft=true", "prerelease=true", "make_latest=false"} <= set(fields)
                return '{"id":123}'
            if method == "POST":
                url = urlsplit(endpoint)
                assert url.netloc == "uploads.github.com" and url.path == f"/{DRAFT}/assets"
                name, = parse_qs(url.query)["name"]
                assert fields[fields.index("--input") + 1] == name
                if case == "upload" and name == "latest.yml":
                    raise subprocess.CalledProcessError(1, args)
                checksum = "0" * 64 if case == "digest" and name == INSTALLER else digest(name)
                assets.append(dict(name=name, state="uploaded", digest=f"sha256:{checksum}"))
                return ""
            assert method == "PATCH" and endpoint == DRAFT
            assert {"draft=false", "prerelease=true", "make_latest=false"} <= set(fields)
            assert [asset["name"] for asset in assets] == list(FILES)
            return ""

        monkeypatch.setattr(subprocess, "check_output", fake_gh)
        return writes, lambda: exec(code, {})

    return run


def test_publishes_new_version_only_after_uploading_to_its_own_draft(publisher):
    writes, publish = publisher()
    publish()
    assert writes[:2] == [("POST", f"{REPO}/git/refs"), ("POST", f"{REPO}/releases")]
    assert len(writes) == 7 and writes[-1] == ("PATCH", DRAFT)


@pytest.mark.parametrize("case", ["release", "tag"])
def test_existing_version_is_left_intact(publisher, case):
    writes, publish = publisher(case)
    with pytest.raises(SystemExit) as error:
        publish()
    assert error.value.code == 0 and not writes


@pytest.mark.parametrize(("case", "error", "attempts"), [
    ("read", subprocess.CalledProcessError, 0),
    ("race", subprocess.CalledProcessError, 1),
    ("upload", subprocess.CalledProcessError, 5),
    ("digest", SystemExit, 6),
    ("moved", SystemExit, 6),
])
def test_failure_never_makes_the_draft_public(publisher, case, error, attempts):
    writes, publish = publisher(case)
    with pytest.raises(error):
        publish()
    assert len(writes) == attempts and all(method == "POST" for method, _ in writes)


def test_corrupt_artifact_never_reserves_the_tag(publisher):
    Path(INSTALLER).write_bytes(b"corrupt installer")
    writes, publish = publisher()
    with pytest.raises(SystemExit, match="checksums"):
        publish()
    assert not writes
