"""Local supervisor ownership and state, released by the OS even on a crash."""

import errno
import os
import time
from contextlib import contextmanager
from pathlib import Path

from .runner import _lock_exclusive, _unlock


def _acquire(handle):
    try:
        _lock_exclusive(handle)
    except OSError as exc:
        if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
            raise
        return False
    return True


@contextmanager
def supervisor(path):
    # Windows locks byte zero. Keep the readable status after that byte.
    with open(str(path) + ".supervisor", "a+b", buffering=0) as handle:
        # A concurrent status probe briefly owns the same lock.
        deadline = time.monotonic() + 1
        while not _acquire(handle):
            if time.monotonic() >= deadline:
                raise SystemExit("Subot is already running")
            time.sleep(0.05)
        try:
            def report(state):
                handle.truncate(1)
                handle.seek(1)
                handle.write(state.encode("ascii"))

            report("starting")
            yield report
        finally:
            _unlock(handle)


def status(path):
    marker = Path(str(path) + ".supervisor")
    if marker.exists():
        with marker.open("r+b", buffering=0) as handle:
            if not _acquire(handle):
                handle.seek(1)
                state = handle.read(16)
                if state in (b"running", b"restarting", b"stopping"):
                    return state.decode("ascii")
                return "starting"
            _unlock(handle)
    # Older versions and --once own only the worker lock.
    worker = Path(str(path) + ".lock") if os.name == "nt" else Path(path)
    if worker.exists():
        with worker.open("r+b") as handle:
            if not _acquire(handle):
                return "unmanaged"
            _unlock(handle)
    return "stopped"
