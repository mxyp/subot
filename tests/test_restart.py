import json
import threading

import pytest

from subot_core.state import StateStore

URL = "https://www.vinted.it/catalog?search_text=test"


@pytest.fixture
def local(tmp_path):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps(dict(search_urls=[URL], use_llm=False,
                                   ntfy_server="https://ntfy.sh", ntfy_topic="private",
                                   poll_interval_min=5, poll_interval_max=10)))
    return cfg


def test_restart_request_lifecycle(tmp_path):
    import time
    from concurrent.futures import ThreadPoolExecutor
    from subot_core import restart

    state_path = tmp_path / "state.sqlite3"
    assert restart.request_restart(state_path) == "offline"
    with StateStore(state_path) as store, ThreadPoolExecutor() as pool:
        db = store.connection
        waiting = pool.submit(restart.request_restart, state_path, 3)
        deadline = time.monotonic() + 2
        while not (token := restart.take_request(db)):
            assert time.monotonic() < deadline
            time.sleep(0.01)
        assert restart.take_request(db) is None
        assert restart.request_restart(state_path) == "busy"
        restart.finish(db, token, "ready")
        assert waiting.result() == "ready"


def test_invalid_restart_keeps_worker_running(local, monkeypatch):
    from subot_core import cli

    state_path = local.with_name("state.sqlite3")
    monkeypatch.setattr(cli, "CONFIG_PATH", local)
    monkeypatch.setattr(cli, "STATE_PATH", state_path)
    cfg = cli.load_config(local)
    local.write_text("{}", encoding="utf-8")
    with StateStore(state_path) as store:
        store.connection.execute("INSERT INTO bot_restart VALUES (1,'test','requested',9999999999)")

        def supervise(*args, restart_requested, **kwargs):
            assert not restart_requested()
            return 0

        monkeypatch.setattr(cli, "run_supervisor", supervise)
        assert cli.run_continuously(cfg, [URL]) == 0
        assert store.connection.execute("SELECT status FROM bot_restart").fetchone()[0] == "invalid"


@pytest.mark.parametrize("startup", ["worker_first", "poller_first", "poller_failed", "early_exit"])
def test_restart_requires_both_children(local, monkeypatch, startup):
    from subot_core import cli, runner

    state_path = local.with_name("state.sqlite3")
    monkeypatch.setattr(cli, "CONFIG_PATH", local)
    monkeypatch.setattr(cli, "STATE_PATH", str(state_path))
    monkeypatch.setattr(runner, "_ignore_sigint_in_child", lambda: None)
    monkeypatch.setattr(runner, "configure_logging", lambda: None)
    cfg = cli.load_config(local)
    with StateStore(state_path) as store:
        db = store.connection
        db.execute("INSERT INTO bot_restart VALUES (1,'test','requested',9999999999)")

        def status():
            return db.execute("SELECT status FROM bot_restart").fetchone()[0]

        def supervise(poller, worker, *, poller_args, worker_args, restart_requested, **kwargs):
            if status() == "requested":
                assert restart_requested()
                return 0
            if startup == "early_exit":
                return 1
            # Run initialization only, without fetching or delivering listings.
            stop = threading.Event()
            stop.set()
            children = [(worker, worker_args), (poller, poller_args)]
            if startup == "poller_first":
                children.reverse()
            for index, (target, args) in enumerate(children):
                target(stop, None, False, *args)
                assert not restart_requested()
                if index == 0:
                    assert status() == "restarting"
                    if startup == "poller_failed":
                        return 1
            assert status() == "ready"
            return 0

        monkeypatch.setattr(cli, "run_supervisor", supervise)
        failed = startup in ("poller_failed", "early_exit")
        assert cli.run_continuously(cfg, [URL]) == int(failed)
        assert status() == ("failed" if failed else "ready")
