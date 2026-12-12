"""Explicit, detached checkouts. Never clean up or integrate a worker's changes."""
from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess


class WorktreeError(RuntimeError):
    """An actionable diagnostic that does not include Git output or configuration."""


def _git_program(env):
    name = "git.exe" if os.name == "nt" else "git"
    # Windows bare executable lookup can prefer the current checkout over the host's PATH.
    for directory in os.get_exec_path(env):
        if os.path.isabs(directory):
            candidate = Path(directory) / name
            if candidate.is_file() and os.access(candidate, os.X_OK):
                return str(candidate)
    raise WorktreeError("Git is not available on the host's absolute PATH entries.")


def _git(cwd, *args, ok=(0,)):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1", GIT_ATTR_NOSYSTEM="1",
               GIT_ALLOW_PROTOCOL="")
    try:
        result = subprocess.run([_git_program(env), "--no-pager", "-c", "core.fsmonitor=false", "-c",
                                 f"core.hooksPath={os.devnull}", "-c", "submodule.recurse=false", *args],
                                cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=90, check=False,
                                **({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}))
    except (OSError, subprocess.TimeoutExpired):
        raise WorktreeError("Could not run Git for swarm worktree isolation.") from None
    if result.returncode not in ok:
        raise WorktreeError("Git refused the swarm worktree operation; inspect the checkout before retrying.")
    return result.stdout.decode("utf-8", errors="surrogateescape").strip("\r\n")


def _repo(cwd):
    root = Path(_git(cwd, "rev-parse", "--show-toplevel")).resolve(strict=True)
    common = Path(_git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve(strict=True)
    return root, common


def source(cwd, storage):
    root, common = _repo(cwd)
    if root == storage or root in storage.parents:
        raise ValueError("Isolated swarm state must be outside the source checkout.")
    revision = _git(cwd, "rev-parse", "--verify", "HEAD^{commit}")
    if not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", revision):
        raise ValueError("Unable to pin the source checkout commit.")
    return {"root": str(root), "common": str(common), "revision": revision, "relative": str(cwd.relative_to(root))}


def checkout(spec, path, *, reuse=False):
    path = Path(path)
    root = Path(spec["root"])
    if _repo(root) != (root, Path(spec["common"])):
        raise WorktreeError("The original Git checkout was replaced.")
    if path.resolve() != path:
        raise WorktreeError("A swarm worktree path has been redirected on disk.")
    if reuse:
        if not path.is_dir():
            raise WorktreeError("The previously prepared worktree is missing; it was not recreated.")
        listed = _git(root, "worktree", "list", "--porcelain", "-z").split("\0")
        registered = any(Path(entry[9:]).resolve() == path for entry in listed if entry.startswith("worktree "))
        if not registered or _repo(path) != (path, Path(spec["common"])):
            raise WorktreeError("An unrelated or incomplete entry occupies the swarm worktree; it was kept intact.")
    else:
        if path.exists():
            raise WorktreeError("An unconfirmed worktree path already exists; it was kept intact for inspection.")
        # A checkout can invoke a configured filter before any worker shell policy runs.
        blocking = r"^filter\..*\.(smudge|process|required)$|^remote\..*\.promisor$|^extensions\.partialclone$"
        if _git(root, "config", "--name-only", "--get-regexp", blocking, ok=(0, 1)):
            raise WorktreeError("Swarm worktrees require a complete local repository without checkout filters.")
        path.parent.mkdir(mode=0o777 if os.name == "nt" else 0o700, parents=True, exist_ok=True)
        _git(root, "worktree", "add", "--detach", "--", str(path), spec["revision"])
    cwd = path / spec["relative"]
    if not cwd.is_dir() or path not in (cwd.resolve(), *cwd.resolve().parents):
        raise WorktreeError("The requested directory is outside the detached worktree or absent from its commit.")
    return cwd
