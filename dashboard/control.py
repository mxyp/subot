"""Launch the local bot and serialize dashboard commands."""

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from subot_core import restart, runtime


_lock = threading.Lock()


def _start(path):
    root = Path(path).resolve().parent
    options = ({"creationflags": subprocess.CREATE_NO_WINDOW}
               if os.name == "nt" else {"start_new_session": True})
    with (root / "subot.log").open("ab") as log:
        child = subprocess.Popen(
            [sys.executable, str(root / "subot.py")], cwd=root,
            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, **options,
        )
    threading.Thread(target=child.wait, daemon=True).start()
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if child.returncode is not None:
            return "failed"
        if runtime.status(path) == "running":
            return "ready"
        time.sleep(0.2)
    return "unknown"


def command(path, action):
    if not _lock.acquire(blocking=False):
        return "busy"
    try:
        state = runtime.status(path)
        if action == "start":
            return _start(path) if state == "stopped" else "busy"
        if state != "running":
            return "offline" if state == "stopped" else "busy"
        return restart.request_restart(path, stop=action == "stop")
    finally:
        _lock.release()
