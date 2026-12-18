"""Command-line entry point for the Subito watcher."""

import argparse
import logging
import os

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
    validate_notification_settings(cfg)
    if not args.once:
        poll_interval_bounds(cfg)
    if llm_enabled(cfg):
        get_openrouter_settings(cfg)
        load_llm_prompts()
    else:
        get_retry_limit(cfg, default=3)
    initialize_state(STATE_PATH)
    once_failure_boundary = queue_failure_boundary(STATE_PATH) if args.once else 0
    return run_supervisor(
        run_poller_process,
        run_worker_process,
        once=args.once,
        worker_done=(
            lambda: queue_is_successful(STATE_PATH, once_failure_boundary)
        ) if args.once else None,
        poller_args=(cfg, search_urls, STATE_PATH),
        worker_args=(cfg, STATE_PATH),
    )
