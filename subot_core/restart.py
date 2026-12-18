"""Single-use restart requests shared by the dashboard and the running bot."""

import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path


def request_restart(path, timeout=85):
    if not Path(path).exists():
        return "offline"
    token = uuid.uuid4().hex
    with closing(sqlite3.connect(path, isolation_level=None, timeout=3)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='bot_restart'").fetchone():
            return "offline"
        now = time.time()
        changed = db.execute("""
            INSERT INTO bot_restart VALUES (1, ?, 'requested', ?)
            ON CONFLICT(id) DO UPDATE SET token=excluded.token,
                status='requested', expires=excluded.expires
            WHERE status NOT IN ('requested','restarting') OR expires <= ?
        """, (token, now + 5, now)).rowcount
        if not changed:
            return "busy"
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            row = db.execute("SELECT status, expires FROM bot_restart WHERE token=?", (token,)).fetchone()
            if not row:
                return "unknown"
            status, expires = row
            if status not in ("requested", "restarting"):
                return status
            if expires <= time.time():
                return "offline" if status == "requested" else "unknown"
            time.sleep(0.2)
        return "unknown"


def take_request(db):
    row = db.execute("SELECT token FROM bot_restart WHERE status='requested' AND expires>?",
                     (time.time(),)).fetchone()
    if row and db.execute("""
        UPDATE bot_restart SET status='restarting', expires=?
        WHERE token=? AND status='requested' AND expires>?
    """, (time.time() + 85, row[0], time.time())).rowcount:
        return row[0]
    return None


def finish(db, token, status):
    db.execute("UPDATE bot_restart SET status=? WHERE token=? AND status='restarting'",
               (status, token))
