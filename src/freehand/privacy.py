"""Local checks on content about to leave the Git panel. Never echo a match."""
from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess

from freehand.runtime import osutil

EMAIL = re.compile(rb"[a-zA-Z0-9._%+-]{1,128}@([a-zA-Z0-9.-]{1,190}\.[a-zA-Z]{2,32})\b")
EXAMPLES = {b"example.org", b"example.com", b"example.net", b"users.noreply.github.com", b"noreply.github.com"}
KEY = re.compile(rb"-----BEGIN (?:OPENSSH |RSA |EC |DSA )?PRIVATE KEY-----"
                 rb"|\b(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[A-Za-z0-9_-]{20,}"
                 rb"|\bAKIA[A-Z0-9]{16}\b"
                 rb"|(?i:\b(?:password|api[_-]?key|access[_-]?token|client[_-]?secret)[\"']?\s*[:=]\s*"
                 rb"[\"']?[A-Za-z0-9+/=_-]{16,})")
PROFILE = re.compile(rb"(?i)(?:^|/)(?:(?:\.freehand|\.codex|\.t3)/(?:skills/|plugins/|.*\.sqlite|"
                     rb"auth\.json|settings\.json|config\.toml)|\.env(?:$|\.(?!example$|sample$|template$))|"
                     rb"id_rsa$|id_ed25519$|credentials\.json$|.*\.pfx$|.*\.p12$)")
PERSONAL = re.compile(rb"(?i)\b[A-Z]:[\\/]+Users[\\/]+(?!public[\\/]|default[\\/]|runneradmin[\\/])[\w.-]+")
LIMIT = 16 * 1024 * 1024


def inspect(data: bytes):
    flags = set()
    for address in EMAIL.finditer(data):
        domain = address[1].lower()
        if domain not in EXAMPLES and not domain.endswith((b".test", b".invalid", b".example", b".localhost")):
            flags.add("e-mail")
            break
    if KEY.search(data):
        flags.add("possível credencial")
    if PERSONAL.search(data):
        flags.add("pasta pessoal")
    return flags


def _read(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1")
    try:
        result = subprocess.run(["git", "--no-pager", *args], stdin=subprocess.DEVNULL,
                                cwd=root, env=env, timeout=30, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, **osutil.popen_group_kwargs())
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("Falha ao verificar o repositório local.") from None
    if result.returncode or len(result.stdout) > LIMIT:
        raise ValueError("Verificação incompleta. Confira o repositório e o tamanho das alterações.")
    return result.stdout


def scan(root: Path, *, outgoing=False, message=""):
    options = ("--no-color", "--no-ext-diff", "--no-textconv", "--no-renames", "--unified=0", "--diff-filter=ACMT")
    flags = inspect(message.encode())
    if outgoing:
        # A diff filter hides empty and deletion-only commits. Always inspect their metadata too.
        revisions = ("HEAD", "--not", "--remotes", "--")
        metadata = _read(root, "log", "--no-notes", "--format=%ae %ce%n%B", "--no-patch", *revisions)
        flags.update(inspect(metadata))
        patch = _read(root, "log", "--format=", "--no-notes", "--diff-merges=first-parent",
                      "-p", *options, *revisions)
    else:
        for name in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
            flags.update(inspect(_read(root, "var", name)))
        patch = _read(root, "diff", "--cached", *options, "--")
    for row in patch.splitlines():
        if row.startswith((b"+++ b/", b"diff --git a/")) and PROFILE.search(row[6:]):
            flags.add("arquivo privado")
        if row.startswith(b"+"):
            # The added-line marker is not part of a decorator or email address.
            flags.update(inspect(row[1:]))
    return flags


def report(flags):
    if flags:
        return "Revise antes de publicar · " + ", ".join(sorted(flags)) + ". Nenhum valor foi exibido."
    return "Sem indícios nos metadados e nas adições textuais verificadas. Revise arquivos binários à parte."


def command(root, args):
    if args not in ("", "--outgoing"):
        raise ValueError("Use /privacy para o índice ou /privacy --outgoing para commits locais.")
    return report(scan(root, outgoing=bool(args)))

def guard(root, *, outgoing=False, message=""):
    from freehand.workbench import WorkbenchError
    try:
        flags = scan(root, outgoing=outgoing, message=message)
    except ValueError as exc:
        raise WorkbenchError(str(exc)) from None
    if flags:
        raise WorkbenchError(report(flags) + " Confira o índice, a identidade Git e os commits locais.")
