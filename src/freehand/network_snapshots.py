"""Checkpoint plain Windows network folders without running a serial Git walk over SMB."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor, wait
from contextlib import contextmanager
from contextvars import ContextVar, copy_context

from freehand import network_layout
from freehand.runtime import osutil


POLL_S = 0.1
capture_signal = ContextVar("network_snapshot_cancelled", default=None)


class Cancelled(InterruptedError):
    pass


def check_cancelled():
    signal = capture_signal.get()
    if signal is not None and signal.is_set():
        raise Cancelled("Network checkpoint cancelled.")


def write_text(path, text, *, fsync=False):
    if capture_signal.get() is None:
        osutil.atomic_write_text(path, text, fsync=fsync)
        return
    check_cancelled()
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="wb") as stream:
            tmp = Path(stream.name)
            stream.write(text.encode("utf-8"))
            stream.flush()
            if fsync:
                os.fsync(stream.fileno())
        check_cancelled()
        osutil.replace_file(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


@contextmanager
def _read_pool(workers):
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        yield pool
    finally:
        # A filesystem call already in the OS may still be blocked. Its worker only reads.
        pool.shutdown(wait=False, cancel_futures=True)


def _ordered(pool, fn, iterable):
    items, queued = iter(iterable), deque()
    signal = capture_signal.get()
    while True:
        while len(queued) < 64:
            check_cancelled()
            try:
                item = next(items)
            except StopIteration:
                break
            queued.append(pool.submit(copy_context().run, fn, item))
        if not queued:
            return
        future = queued.popleft()
        while not future.done():
            wait((future,), timeout=POLL_S if signal is not None else None)
            check_cancelled()
        check_cancelled()
        yield future.result()


def read_call(fn, *args, **kwargs):
    """Wait cooperatively for a read without handing write access to the worker."""
    if capture_signal.get() is None:
        return fn(*args, **kwargs)
    with _read_pool(1) as pool:
        return next(_ordered(pool, lambda _: fn(*args, **kwargs), (None,)))


def run_git(command, *, cwd, env, timeout, cancelled=None, stdin=subprocess.DEVNULL, text=True):
    """Bound a Git invocation, including helpers inheriting its pipes."""
    if cancelled is not None and cancelled.is_set():
        raise Cancelled("Network checkpoint cancelled.")
    job = osutil.create_process_job()
    try:
        encoding = dict(encoding="utf-8", errors="replace") if text else {}
        streaming = callable(stdin)
        output = subprocess.DEVNULL if streaming else subprocess.PIPE
        proc = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.PIPE if streaming else stdin,
                                stdout=output, stderr=output,
                                **encoding, **osutil.popen_group_kwargs())
        try:
            osutil.assign_process_job(job, proc)
            if streaming:
                # Keep the cancellation loop responsive even if Git stops draining its input.
                class Sink:
                    deadline = None

                    def write(self, data):
                        self.deadline = time.monotonic() + timeout
                        proc.stdin.write(data)
                        self.deadline = None

                sink = Sink()

                def feed():
                    with proc.stdin:
                        stdin(sink)
                        sink.deadline = time.monotonic() + timeout

                with _read_pool(1) as pool:
                    writer = pool.submit(copy_context().run, feed)
                    while not writer.done():
                        check_cancelled()
                        limit = sink.deadline
                        if limit is not None and time.monotonic() >= limit:
                            raise subprocess.TimeoutExpired(command, timeout)
                        wait((writer,), timeout=POLL_S)
                    writer.result()
                proc.stdin = None
            deadline = time.monotonic() + timeout
            while True:
                if cancelled is not None and cancelled.is_set():
                    raise Cancelled("Network checkpoint cancelled.")
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(command, timeout)
                try:
                    out, err = proc.communicate(timeout=min(POLL_S, remaining) if cancelled is not None else remaining)
                except subprocess.TimeoutExpired:
                    continue
                if cancelled is not None and cancelled.is_set():
                    raise Cancelled("Network checkpoint cancelled.")
                return subprocess.CompletedProcess(command, proc.returncode, out, err)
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


def _scan(root, excluded, db=None):
    def scan(folder):
        check_cancelled()
        found, children = {}, []
        try:
            with os.scandir(root / folder) as entries:
                for entry in entries:
                    check_cancelled()
                    name = entry.name
                    path = folder + name
                    if name.lower() in {".git", ".gitattributes"}:
                        return path  # Keep native Git semantics for submodules, filters and attributes.
                    info = entry.stat(follow_symlinks=False)
                    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
                        return path
                    if stat.S_ISDIR(info.st_mode):
                        if name not in excluded:
                            children.append(path + "/")
                    elif stat.S_ISREG(info.st_mode):
                        found[path] = [info.st_size, info.st_mtime_ns, info.st_ctime_ns]
        except Cancelled:
            raise
        except OSError:
            if not folder:
                raise
            return {}, [], folder
        return found, children, None

    files, pending, unavailable = {}, [""], []
    with _read_pool(24) as pool:
        while pending:
            batch, pending = pending, []
            for result in _ordered(pool, scan, batch):
                if isinstance(result, str):
                    if db is not None:
                        network_layout.remember(db, result)
                    return None
                contents, children, error = result
                files.update(contents)
                pending.extend(children)
                if error:
                    unavailable.append(error)
    return files, unavailable


def _read(root, path, stamp):
    check_cancelled()
    with (root / path).open("rb") as stream:
        data = stream.read(min(stamp[0] + 1, 256 * 1024))
        if len(data) < stamp[0]:
            data = bytearray(data)
            while len(data) < stamp[0]:
                check_cancelled()
                chunk = stream.read(min(256 * 1024, stamp[0] + 1 - len(data)))
                if not chunk:
                    break
                data.extend(chunk)
        check_cancelled()
        info = os.fstat(stream.fileno())
    check_cancelled()
    if info.st_size != stamp[0] or len(data) != stamp[0] or info.st_mtime_ns != stamp[1]:
        raise OSError("A network file changed while being snapshotted. Retry the checkpoint.")
    return bytes(data)


def _path(path):
    # Quote for fast-import, which otherwise interprets leading quotes and control characters.
    return json.dumps(path, ensure_ascii=False).encode("utf-8")


def _ignore_files(files):
    for name in files:
        check_cancelled()
        if name.rsplit("/", 1)[-1].lower() == ".gitignore":
            yield name


def commit(store, message, exclusions, limit, literal, error, recheck, git_executable):
    """Store changed bytes in a private Git pack."""
    root, db = store.workdir, store.git_dir
    check_cancelled()
    if read_call(network_layout.native, root, db):
        check_cancelled()
        store.unavailable = ()
        return None
    scan = _scan(root, {p[:-1] for p in exclusions if p.endswith("/")}, db)
    check_cancelled()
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
    cache = db / "network-index.json"
    try:
        saved = json.loads(read_call(cache.read_bytes))
        prior = saved["files"] if saved["commit"] == head and isinstance(saved["files"], dict) else {}
    except Cancelled:
        raise
    except (OSError, ValueError, KeyError, TypeError):
        prior = {}
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    git = [git_executable, "-c", "core.fsmonitor=false", "--git-dir=" + str(db)]
    opts = dict(env=env, timeout=30, cancelled=capture_signal.get())
    # Ask Git to apply its real ignore rules against a local skeleton, including user-level exclusions.
    new = files.keys() - tracked
    if new:
        with tempfile.TemporaryDirectory(dir=db) as shadow, tempfile.TemporaryFile(dir=db) as paths:
            with _read_pool(16) as pool:
                for name, data in _ordered(pool, lambda p: (p, _read(root, p, files[p])), _ignore_files(files)):
                    target = Path(shadow) / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
            for name in new:
                check_cancelled()
                paths.write(name.encode() + b"\0")
            paths.seek(0)
            result = run_git([*git, "--work-tree=" + shadow, "check-ignore", "--no-index", "-z", "--stdin"],
                             cwd=shadow, stdin=paths, text=False, **opts)
            if result.returncode not in (0, 1):
                raise error("Could not verify Git exclusions for this network folder.")
            for name in result.stdout.decode().split("\0")[:-1]:
                check_cancelled()
                files.pop(name, None)
        big = [p for p in files.keys() - tracked if files[p][0] > limit]
        if big:
            with (db / "info/exclude").open("a", encoding="utf-8") as f:
                for name in big:
                    check_cancelled()
                    f.write("/" + literal(name) + "\n")
                    del files[name]
            store.left_out = getattr(store, "left_out", 0) + len(big)
    # A safe restore must re-read affected paths even if an editor preserved timestamps.
    verify = set(recheck)
    changed = sorted(p for p in files if p in verify or p not in tracked or files[p] != prior.get(p))
    check_cancelled()
    if head and not changed and tracked == files.keys():
        store.unavailable = missing
        if message == "now":
            return head
        # Keep a unique checkpoint per turn, reusing the verified tree without importing or rebuilding the index.
        revision = store._git("commit-tree", head + "^{tree}", "-p", head, "-m", message).strip()
        store._git("update-ref", "HEAD", revision, head)
        write_text(cache, json.dumps({"commit": revision, "files": files}))
        return revision
    branch = store._git("symbolic-ref", "HEAD").strip()
    # Fast-import writes inside the existing private repository, never in the project.
    # Stream bounded batches. A large first checkpoint must not need a second uncompressed copy.
    def stream(out):
        label = message.encode()
        with _read_pool(16) as pool:
            out.write(f"commit {branch}\ncommitter freehand <freehand@localhost> {int(time.time())} +0000\n"
                      f"data {len(label)}\n".encode() + label + b"\n")
            if head:
                out.write(f"from {head}\n".encode())
            for name in sorted(tracked - files.keys()):
                check_cancelled()
                out.write(b"D " + _path(name) + b"\n")
            for name, data in _ordered(pool, lambda p: (p, _read(root, p, files[p])), changed):
                out.write(b"M 100644 inline " + _path(name) + f"\ndata {len(data)}\n".encode())
                out.write(data)
                out.write(b"\n")
            out.write(b"\ndone\n")

    result = run_git([*git, "-c", "core.compression=1", "fast-import", "--quiet", "--done"], cwd=db,
                     stdin=stream, text=False, **opts)
    if result.returncode:
        raise error("Git failed to write the network checkpoint.")
    revision = store._git("rev-parse", "HEAD").strip()
    store._git("read-tree", revision)
    write_text(cache, json.dumps({"commit": revision, "files": files}))
    store.unavailable = missing
    return revision
