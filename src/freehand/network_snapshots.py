"""Checkpoint plain Windows network folders without running a serial Git walk over SMB."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

from freehand.runtime import osutil


def run_git(command, *, cwd, env, timeout, cancelled=None):
    """Bound a Git for Windows invocation, including helpers inheriting its pipes."""
    if cancelled is not None and cancelled.is_set():
        raise InterruptedError("Network checkpoint cancelled.")
    job = osutil.create_process_job()
    try:
        proc = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            osutil.assign_process_job(job, proc)
            deadline = time.monotonic() + timeout
            while True:
                if cancelled is not None and cancelled.is_set():
                    raise InterruptedError("Network checkpoint cancelled.")
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(command, timeout)
                try:
                    out, err = proc.communicate(timeout=min(0.25, remaining) if cancelled is not None else remaining)
                    return subprocess.CompletedProcess(command, proc.returncode, out, err)
                except subprocess.TimeoutExpired:
                    continue
        except BaseException:
            # subprocess.run on Windows can wait forever draining a pipe held by the Git launcher child.
            osutil.kill_process_tree(proc, job)
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
            raise
    finally:
        osutil.close_process_job(job)


def remote(path: Path) -> bool:
    if os.name != "nt":
        return False
    import ctypes
    return bool(path.anchor) and ctypes.windll.kernel32.GetDriveTypeW(str(path.anchor)) == 4  # remote drive


def _scan(root, excluded):
    def scan(folder):
        found, children = {}, []
        try:
            with os.scandir(root / folder) as entries:
                for entry in entries:
                    name = entry.name
                    if name.lower() in {".git", ".gitattributes"}:
                        return None  # Keep native Git semantics for submodules, filters and attributes.
                    path = folder + name
                    info = entry.stat(follow_symlinks=False)
                    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
                        return None
                    if stat.S_ISDIR(info.st_mode):
                        if name not in excluded:
                            children.append(path + "/")
                    elif stat.S_ISREG(info.st_mode):
                        found[path] = [info.st_size, info.st_mtime_ns, info.st_ctime_ns]
        except OSError:
            if not folder:
                raise
            return {}, [], folder
        return found, children, None

    files, pending, unavailable = {}, [""], []
    with ThreadPoolExecutor(max_workers=24) as pool:
        while pending:
            batch, pending = pending, []
            for result in pool.map(scan, batch):
                if result is None:
                    return None
                contents, children, error = result
                files.update(contents)
                pending.extend(children)
                if error:
                    unavailable.append(error)
    return files, unavailable


def _read(root, path, stamp):
    with (root / path).open("rb") as stream:
        data = stream.read(stamp[0] + 1)
        info = os.fstat(stream.fileno())
    if info.st_size != stamp[0] or len(data) != stamp[0] or info.st_mtime_ns != stamp[1]:
        raise OSError("A network file changed while being snapshotted. Retry the checkpoint.")
    return data


def _path(path):
    # Quote for fast-import, which otherwise interprets leading quotes and control characters.
    return json.dumps(path, ensure_ascii=False).encode("utf-8")


def commit(store, message, exclusions, limit, literal, error, recheck):
    """Store changed bytes directly in a private Git pack. No uncompressed working copy is retained."""
    root, db = store.workdir, store.git_dir
    scan = _scan(root, {p[:-1] for p in exclusions if p.endswith("/")})
    if scan is None:
        store.unavailable = ()
        return None
    files, unavailable = scan
    head = store._git("rev-parse", "--verify", "--quiet", "HEAD", check=False).strip()
    tracked = set(store._git("ls-tree", "-r", "--name-only", "-z", head).split("\0")[:-1]) if head else set()
    missing = tuple(x.casefold() for x in unavailable)
    if missing and any(path.casefold().startswith(missing) for path in tracked):
        raise error("Cannot read a previously saved directory. Previous snapshots were kept.")
    if message == "now" and store.unavailable and any(p.casefold().startswith(store.unavailable) for p in files):
        raise error("An inaccessible folder reappeared. Its contents cannot be attributed to this turn.")
    store.unavailable = missing
    cache = db / "network-index.json"
    try:
        saved = json.loads(cache.read_bytes())
        prior = saved["files"] if saved["commit"] == head and isinstance(saved["files"], dict) else {}
    except (OSError, ValueError, KeyError, TypeError):
        prior = {}
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    git = ["git", "-c", "core.fsmonitor=false", "--git-dir=" + str(db)]
    opts = dict(env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    # Ask Git to apply its real ignore rules against a local skeleton, including user-level exclusions.
    new = files.keys() - tracked
    if new:
        with tempfile.TemporaryDirectory(dir=db) as shadow:
            for name, stamp in files.items():
                if name.rsplit("/", 1)[-1].lower() == ".gitignore":
                    target = Path(shadow) / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(_read(root, name, stamp))
            result = subprocess.run([*git, "--work-tree=" + shadow, "check-ignore", "--no-index", "-z", "--stdin"],
                                    cwd=shadow, input=("\0".join(new) + "\0").encode(), capture_output=True,
                                    timeout=30, **opts)
            if result.returncode not in (0, 1):
                raise error("Could not verify Git exclusions for this network folder.")
            for name in result.stdout.decode().split("\0")[:-1]:
                files.pop(name, None)
        big = [p for p in files.keys() - tracked if files[p][0] > limit]
        if big:
            with (db / "info/exclude").open("a", encoding="utf-8") as f:
                for name in big:
                    f.write("/" + literal(name) + "\n")
                    del files[name]
            store.left_out = getattr(store, "left_out", 0) + len(big)
    # A safe restore must re-read affected paths even if an editor preserved timestamps.
    verify = set(recheck)
    changed = sorted(p for p in files if p in verify or p not in tracked or files[p] != prior.get(p))
    if head and not changed and tracked == files.keys() and message == "now":
        return head
    branch = store._git("symbolic-ref", "HEAD").strip()
    # Fast-import writes inside the existing private repository, never in the project.
    # --done prevents a failed read from publishing a truncated tree on EOF.
    label = message.encode()
    with tempfile.TemporaryFile(dir=db) as errors, ThreadPoolExecutor(max_workers=16) as pool:
        with subprocess.Popen([*git, "-c", "core.compression=1", "fast-import", "--quiet", "--done"],
                              cwd=db, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errors, **opts) as proc:
            try:
                out = proc.stdin
                out.write(f"commit {branch}\ncommitter freehand <freehand@localhost> {int(time.time())} +0000\n"
                          f"data {len(label)}\n".encode() + label + b"\n")
                if head:
                    out.write(f"from {head}\n".encode())
                for name in sorted(tracked - files.keys()):
                    out.write(b"D " + _path(name) + b"\n")
                for i in range(0, len(changed), 64):
                    batch = changed[i:i + 64]
                    reads = pool.map(lambda p: _read(root, p, files[p]), batch)
                    for name, data in zip(batch, reads):
                        out.write(b"M 100644 inline " + _path(name) + f"\ndata {len(data)}\n".encode())
                        out.write(data)
                        out.write(b"\n")
                out.write(b"\ndone\n")
                out.close()
                if proc.wait(timeout=30):
                    raise error("Git failed to write the network checkpoint.")
            except BaseException:
                if proc.poll() is None:
                    proc.kill()
                raise
    revision = store._git("rev-parse", "HEAD").strip()
    store._git("read-tree", revision)
    osutil.atomic_write_text(cache, json.dumps({"commit": revision, "files": files}))
    return revision
