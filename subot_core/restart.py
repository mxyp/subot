"""Single-use restart requests shared by the dashboard and the running bot."""

import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path


def request_restart(path, timeout=85, *, stop=False):
    if not Path(path).exists():
        return "offline"
    token = uuid.uuid4().hex
    requested = "stop_requested" if stop else "requested"
    with closing(sqlite3.connect(path, isolation_level=None, timeout=3)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='bot_restart'").fetchone():
            return "offline"
        now = time.time()
        changed = db.execute("""
            INSERT INTO bot_restart VALUES (1, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET token=excluded.token,
                status=excluded.status, expires=excluded.expires
            WHERE status NOT IN ('requested','restarting','stop_requested','stopping') OR expires <= ?
        """, (token, requested, now + 5, now)).rowcount
        if not changed:
            return "busy"
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            row = db.execute("SELECT status, expires FROM bot_restart WHERE token=?", (token,)).fetchone()
            if not row:
                return "unknown"
            status, expires = row
            if status not in (requested, "restarting", "stopping"):
                return status
            if expires <= time.time():
                return "offline" if status == requested else "unknown"
            time.sleep(0.2)
        return "unknown"


def take_request(db, *, stop=False):
    requested, active = ("stop_requested", "stopping") if stop else ("requested", "restarting")
    row = db.execute("SELECT token FROM bot_restart WHERE status=? AND expires>?",
                     (requested, time.time())).fetchone()
    if row and db.execute("""
        UPDATE bot_restart SET status=?, expires=?
        WHERE token=? AND status=? AND expires>?
    """, (active, time.time() + 85, row[0], requested, time.time())).rowcount:
        return row[0]
    return None


def finish(db, token, status):
    db.execute("UPDATE bot_restart SET status=? WHERE token=? AND status IN ('restarting','stopping')",
               (status, token))
