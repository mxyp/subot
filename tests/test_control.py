import json
import shutil
import time
from pathlib import Path

import pytest

from dashboard import control
from subot_core import runner, runtime


def test_start_retries_while_status_probe_holds_lock(tmp_path, monkeypatch):
    path = tmp_path / "state.sqlite3"
    with (tmp_path / "state.sqlite3.supervisor").open("a+b") as probe:
        assert runtime._acquire(probe)
        waits = []

        def release_probe(delay):
            waits.append(delay)
            runtime._unlock(probe)

        monkeypatch.setattr(runtime.time, "sleep", release_probe)
        with runtime.supervisor(path):
            assert waits == [0.05]
            assert runtime.status(path) == "starting"


def test_status_checks_ownership_and_ignores_stale_state(tmp_path):
    path = tmp_path / "state.sqlite3"
    assert runtime.status(path) == "stopped"
    assert not path.exists()
    with runtime.supervisor(path) as report:
        assert runtime.status(path) == "starting"
        with pytest.raises(SystemExit):
            with runtime.supervisor(path):
                pytest.fail("second supervisor acquired the lock")
        for state in ("running", "restarting", "stopping"):
            report(state)
            assert runtime.status(path) == state
    assert runtime.status(path) == "stopped"
    with runner._worker_state_lock(str(path)):
        assert runtime.status(path) == "unmanaged"
        assert control.command(path, "start") == "busy"


def test_local_bot_lifecycle(tmp_path):
    # Real subprocesses and SQLite, with a stub marketplace in every child.
    root = Path(__file__).resolve().parents[1]
    shutil.copytree(root / "subot_core", tmp_path / "subot_core",
                    ignore=shutil.ignore_patterns("__pycache__"))
    (tmp_path / "subot.py").write_text(
        "from subot_core import subito, cli\n"
        "subito.fetch_page = lambda url: ''\n"
        "subito.extract_items = lambda html: []\n"
        "if __name__ == '__main__': raise SystemExit(cli.main())\n"
    )
    (tmp_path / "config.json").write_text(json.dumps(dict(
        search_urls=["https://www.subito.it/"], use_llm=False,
        ntfy_server="https://invalid.invalid", ntfy_topic="test",
        poll_interval_min=300, poll_interval_max=600,
    )))
    path = tmp_path / "state.sqlite3"
    assert control.command(path, "stop") == "offline"
    try:
        assert control.command(path, "start") == "ready"
        assert runtime.status(path) == "running"
        assert control.command(path, "start") == "busy"
        assert control.command(path, "restart") == "ready"
        assert runtime.status(path) == "running"
    finally:
        if runtime.status(path) == "running":
            assert control.command(path, "stop") == "stopped"
    deadline = time.monotonic() + 5
    while runtime.status(path) != "stopped" and time.monotonic() < deadline:
        time.sleep(0.05)
    assert runtime.status(path) == "stopped"
