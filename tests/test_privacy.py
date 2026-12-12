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


def test_diff_markers_are_not_part_of_added_email_addresses(tmp_path):
    git = repository(tmp_path)
    source = tmp_path / "example.py"
    source.write_text("@pytest.mark.parametrize('x', [1])\ndef test_sample(x):\n    assert x\n", encoding="utf-8")
    git("add", "example.py")
    assert not privacy.scan(tmp_path)
    git("commit", "-m", "Add a parameterized test")
    assert not privacy.scan(tmp_path, outgoing=True)
    source.write_text("+owner@" + "private.org", encoding="utf-8")
    git("add", "example.py")
    assert privacy.scan(tmp_path) == {"e-mail"}


@pytest.mark.parametrize("prefix", ["    ", "- ", "+"])
def test_outgoing_message_indentation_is_not_a_diff_marker(tmp_path, prefix):
    git = repository(tmp_path)
    git("commit", "--allow-empty", "-m", "Fixture subject", "-m", prefix + "fixture@" + "private.org")
    assert privacy.scan(tmp_path, outgoing=True) == {"e-mail"}
