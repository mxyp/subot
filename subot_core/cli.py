"""Command-line entry point for the Subito watcher."""

import argparse
import logging
import multiprocessing
import os
import sqlite3

from . import restart, runtime

from .config import (
    get_openrouter_settings,
    get_notification_channels,
    get_retry_limit,
    get_search_urls,
    llm_enabled,
    load_config,
    poll_interval_bounds,
    url_origin,
    validate_notification_settings,
)
from .logging_config import configure_logging
from .prompts import load_llm_prompts
from .runner import (
    poll_searches_continuously,
    poll_searches_once,
    run_poller_process,
    run_worker_process,
    source_for_url,
)
from .state import StateStore
from .supervisor import run_supervisor


# Resolve paths relative to the project root, not the process working directory.
PACKAGE_DIR = os.path.dirname(os.path.realpath(__file__))
BASE_DIR = os.path.dirname(PACKAGE_DIR)
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
STATE_PATH = os.path.join(BASE_DIR, "state.sqlite3")
LOGGER = logging.getLogger("subot")


def log_startup_config(cfg, dry_run, once):
    """Log safe startup details without query strings or credentials."""

    search_urls = get_search_urls(cfg)
    LOGGER.info(
        "startup searches=%d search_origins=%s notification_channels=%s ntfy_origin=%s poll_interval_min=%s "
        "poll_interval_max=%s dry_run=%s once=%s",
        len(search_urls),
        ",".join(sorted(set(url_origin(url) for url in search_urls))),
        ",".join(get_notification_channels(cfg)),
        url_origin(cfg.get("ntfy_server", "")),
        cfg.get("poll_interval_min"),
        cfg.get("poll_interval_max"),
        dry_run,
        once,
    )


def queue_failure_boundary(state_path):
    """Capture the pre-run failed-listing count without creating state."""

    if not os.path.exists(state_path):
        return 0
    with StateStore(state_path, read_only=True) as store:
        return store.failure_boundary()


def queue_is_successful(state_path, failure_boundary=0):
    """Return whether once-mode queue work ended without new failures."""

    with StateStore(state_path, read_only=True) as store:
        return store.once_successful(failure_boundary)


def open_dry_run_state(state_path):
    """Open existing SQLite state read-only, or use an ephemeral store."""

    if os.path.exists(state_path):
        return StateStore(state_path, read_only=True)
    return StateStore(":memory:")


def initialize_state(state_path):
    """Initialize SQLite before the poller and worker open it concurrently."""

    with StateStore(state_path):
        pass


def main():
    """Parse command-line options, load state, and start polling."""

    configure_logging()
    parser = argparse.ArgumentParser(
        description=(
            "Subito.it, Vinted.it, and Wallapop watcher with ntfy and "
            "Telegram notifications"
        )
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="run a single check and exit",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="do not send notifications or update persistent state",
    )
    args = parser.parse_args()

    cfg = load_config(CONFIG_PATH)
    search_urls = get_search_urls(cfg)
    for search_url in search_urls:
        source_for_url(search_url)
    log_startup_config(cfg, dry_run=args.dry_run, once=args.once)

    if args.dry_run:
        with open_dry_run_state(STATE_PATH) as store:
            if args.once:
                return 1 if poll_searches_once(search_urls, store, True) else 0
            return poll_searches_continuously(cfg, search_urls, store, True)

    # Validate in the parent before child processes are created.  This keeps
    # configuration errors deterministic and avoids logging sensitive values.
    validate_runtime(cfg, args.once)
    initialize_state(STATE_PATH)
    if not args.once:
        with runtime.supervisor(STATE_PATH) as report:
            return run_continuously(cfg, search_urls, report)
    once_failure_boundary = queue_failure_boundary(STATE_PATH)
    return run_supervisor(
        run_poller_process,
        run_worker_process,
        once=True,
        worker_done=lambda: queue_is_successful(STATE_PATH, once_failure_boundary),
        poller_args=(cfg, search_urls, STATE_PATH),
        worker_args=(cfg, STATE_PATH),
    )


def validate_runtime(cfg, once=False):
    validate_notification_settings(cfg)
    if not once:
        poll_interval_bounds(cfg)
    if llm_enabled(cfg):
        get_openrouter_settings(cfg)
        load_llm_prompts()
    else:
        get_retry_limit(cfg, default=3)


def run_continuously(cfg, search_urls, report=None):
    # Open only in the supervisor, never pass this connection to a child.
    db = None
    token = None
    pending = None
    stop_token = None

    def connection():
        nonlocal db
        if db is None:
            db = sqlite3.connect(STATE_PATH, isolation_level=None, timeout=1)
        return db

    def restart_requested():
        nonlocal pending, token, stop_token, starting
        try:
            # The supervisor checks both processes are alive before this callback.
            if starting and poller_ready.is_set() and worker_ready.is_set():
                if report:
                    report("running")
                if token:
                    restart.finish(connection(), token, "ready")
                token = None
                starting = False
            stop_token = restart.take_request(connection(), stop=True)
            if stop_token:
                if report:
                    report("stopping")
                return True
            request = restart.take_request(connection())
        except sqlite3.OperationalError:
            return False
        if not request:
            return False
        try:
            new_cfg = load_config(CONFIG_PATH)
            urls = get_search_urls(new_cfg)
            for url in urls:
                source_for_url(url)
            validate_runtime(new_cfg)
        except (ValueError, TypeError, OSError, AttributeError, OverflowError):
            LOGGER.warning("restart refused: invalid configuration")
            restart.finish(connection(), request, "invalid")
            return False
        pending = (new_cfg, urls, request)
        if report:
            report("restarting")
        return True

    try:
        while True:
            starting = True
            poller_ready = multiprocessing.Event()
            worker_ready = multiprocessing.Event()
            result = run_supervisor(
                run_poller_process, run_worker_process,
                poller_args=(cfg, search_urls, STATE_PATH, poller_ready),
                worker_args=(cfg, STATE_PATH, worker_ready),
                restart_requested=restart_requested,
                shutdown_timeout=35,
            )
            if stop_token:
                restart.finish(connection(), stop_token, "failed" if result else "stopped")
                return result
            if result or not pending:
                if pending or token:
                    restart.finish(connection(), pending[2] if pending else token, "failed")
                return result
            db.close()
            db = None
            cfg, search_urls, token = pending
            pending = None
            log_startup_config(cfg, dry_run=False, once=False)
    finally:
        if db is not None:
            db.close()
