import subprocess

import pytest

from freehand import privacy
from freehand.workbench import WorkbenchError


def repository(tmp_path):
    def git(*args):
        subprocess.run(["git", *args], check=True, cwd=tmp_path, capture_output=True)
    git("init", "-q")
    git("config", "user.email", "123+test@users.noreply.github.com")
    git("config", "user.name", "Fixture")
    git("config", "commit.gpgsign", "false")
    return git


def test_index_checks_and_hides_values(tmp_path):
    git = repository(tmp_path)
    secret = "ghp_" + "z" * 30
    (tmp_path / ".env").write_text(secret, encoding="utf-8")
    git("add", ".env")
    assert privacy.scan(tmp_path) == {"arquivo privado", "possível credencial"}
    with pytest.raises(WorkbenchError) as error:
        privacy.guard(tmp_path)
    assert secret not in str(error.value)
    (tmp_path / ".env").unlink()
    git("add", "-u")
    assert not privacy.scan(tmp_path)
    git("config", "user.email", "fixture@" + "private.org")
    assert privacy.scan(tmp_path) == {"e-mail"}


def test_intermediate_leak_is_not_hidden_by_deletion(tmp_path):
    git = repository(tmp_path)
    f = tmp_path / "notes.txt"
    f.write_text("fixture@" + "private.org")
    git("add", ".")
    git("commit", "-m", "first")
    f.write_text("clean")
    git("commit", "-am", "second")
    assert not privacy.scan(tmp_path)
    assert privacy.scan(tmp_path, outgoing=True) == {"e-mail"}
    assert "private.org" not in privacy.command(tmp_path, "--outgoing")


def test_personal_paths_and_reserved_addresses():
    assert privacy.inspect(b"person@example.org") == set()
    assert privacy.inspect(b"C:" + br"\Users\fixture\file") == {"pasta pessoal"}
    assert privacy.inspect(b"-----BEGIN " + b"PRIVATE KEY-----") == {"possível credencial"}
