"""Polling orchestration for marketplace watchers.

The functions in this module contain the application's polling loop but keep
configuration, persistence, fetching, and notification details in their own
modules.  The logger name is intentionally kept as ``subot`` for compatibility
with the original single-file application and its service configuration.
"""

import logging
import signal
import time
from contextlib import contextmanager
from urllib.parse import urlsplit

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None
    import msvcrt

from curl_cffi.requests.exceptions import RequestException

from .config import (
    get_openrouter_settings,
    get_retry_limit,
    llm_enabled,
    next_sleep,
    poll_interval_bounds,
    url_origin,
)
from .formatting import fmt_price
from .logging_config import configure_logging
from .models import CycleStats
from .notifications import notify
from .openrouter import OpenRouterClient
from .prompts import load_llm_prompts
from .state import StateStore, search_key
from . import subito, vinted, wallapop


LOGGER = logging.getLogger("subot")
WORKER_IDLE_SECONDS = 0.25
_SUBITO_HOSTS = frozenset(("subito.it", "www.subito.it"))
_VINTED_HOSTS = frozenset(("vinted.it", "www.vinted.it"))
_WALLAPOP_HOSTS = wallapop.HOSTS
_UNSUPPORTED_URL_ERROR = (
    "unsupported search URL; expected a Subito.it result URL, a "
    "Vinted.it /catalog URL, or a Wallapop /search URL"
)


def source_for_url(search_url):
    """Return the parser module for a supported search URL.

    Subito result paths are intentionally left open because the existing
    configuration supports multiple geographic and category URL layouts.
    Vinted search pages are restricted to ``/catalog`` and descendants so a
    profile, item, or other non-search page cannot be polled accidentally.
    Wallapop search pages are restricted to ``/search`` for the same reason.
    """

    try:
        parsed = urlsplit(search_url)
        hostname = parsed.hostname
        parsed.port  # Validate a malformed explicit port before any fetch.
    except (AttributeError, TypeError, ValueError) as error:
        raise ValueError(_UNSUPPORTED_URL_ERROR) from error

    if parsed.scheme not in ("http", "https") or not hostname:
        raise ValueError(_UNSUPPORTED_URL_ERROR)

    hostname = hostname.rstrip(".").lower()
    if hostname in _SUBITO_HOSTS:
        return subito

    path = parsed.path or ""
    if hostname in _VINTED_HOSTS and (
        path == "/catalog" or path.startswith("/catalog/")
    ):
        return vinted

    if hostname in _WALLAPOP_HOSTS and path in ("/search", "/app/search"):
        return wallapop

    raise ValueError(_UNSUPPORTED_URL_ERROR)


def _ignore_sigint_in_child():
    """Let the supervisor coordinate Ctrl-C through the shared stop event."""

    signal.signal(signal.SIGINT, signal.SIG_IGN)


@contextmanager
def _worker_state_lock(state_path):
    """Hold the exclusive worker lock for the lifetime of a worker.

    On POSIX the lock is placed on the SQLite state path itself so a second
    supervisor using the same state database cannot recover and process
    claims while the original worker is still alive.  ``flock`` is released
    automatically when the descriptor closes after a normal return or an
    abnormal process exit.

    Windows byte-range locks are mandatory and would block SQLite's own reads
    of the database file, so there the lock lives on a sibling ``.lock`` file.
    """

    lock_path = state_path if fcntl is not None else state_path + ".lock"
    with open(lock_path, "a+") as lock_file:
        try:
            _lock_exclusive(lock_file)
        except OSError as error:
            LOGGER.error(
                "worker lock unavailable state_path=%s",
                state_path,
            )
            raise SystemExit(1) from error

        try:
            yield
        finally:
            _unlock(lock_file)


def _lock_exclusive(lock_file):
    if fcntl is not None:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    else:
        lock_file.seek(0)
        msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)


def _unlock(lock_file):
    if fcntl is not None:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
    else:
        lock_file.seek(0)
        msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)


def poll_search_once(search_url, store, dry_run, stats):
    """Fetch one search and baseline or enqueue listings without waiting.

    The poller never calls the LLM or ntfy.  Outside a first-poll baseline,
    it only stores each globally new, positively priced listing as durable
    work for the independent worker process.
    """

    source = source_for_url(search_url)
    html = source.fetch_page(search_url)
    raw_items = source.extract_items(html)
    stats.fetched = len(raw_items)
    items = [item for raw in raw_items if (item := source.parse_item(raw))]

    key = search_key(search_url)
    if not store.is_search_initialized(key):
        if dry_run:
            stats.matched = sum(
                item["price"] is not None
                and not store.is_listing_known(item["id"])
                for item in items
            )
            return
        inserted = store.initialize_search(key, items)
        if inserted is not None:
            stats.baselined = inserted
            LOGGER.info(
                "search baseline initialized origin=%s listings=%d",
                url_origin(search_url),
                inserted,
            )
            return

    for item in items:
        if item["price"] is None:
            continue
        if dry_run:
            if store.is_listing_known(item["id"]):
                continue
            stats.matched += 1
            continue
        if not store.enqueue_listing(item):
            continue
        stats.matched += 1
        LOGGER.info(
            "listing queued id=%s price=%s subject=%r url=%s",
            item["id"],
            fmt_price(item["price"]),
            item["subject"],
            item["url"],
        )


def run_queued_search(search_url, search_number, search_count, store, dry_run):
    """Run a queue-backed poll and turn fetch/parse errors into stats."""

    stats = CycleStats()
    try:
        poll_search_once(search_url, store, dry_run, stats)
    except RequestException as error:
        stats.failures += 1
        LOGGER.error(
            "fetch failed search=%d/%d origin=%s error_type=%s",
            search_number,
            search_count,
            url_origin(search_url),
            type(error).__name__,
        )
    except (ValueError, KeyError) as error:
        stats.failures += 1
        LOGGER.error(
            "response parsing failed search=%d/%d origin=%s error_type=%s",
            search_number,
            search_count,
            url_origin(search_url),
            type(error).__name__,
        )
    if not dry_run:
        store.record_poll(search_key(search_url), bool(stats.failures))
    return stats


def poll_searches_once(search_urls, store, dry_run, stop_event=None):
    """Poll every search once and return the number of failed searches."""

    failures = 0
    search_count = len(search_urls)
    for index, search_url in enumerate(search_urls, start=1):
        if stop_event is not None and stop_event.is_set():
            break
        stats = run_queued_search(search_url, index, search_count, store, dry_run)
        failures += stats.failures
        log_summary(stats, index, search_count, search_url, None)
    return failures


def poll_searches_continuously(cfg, search_urls, store, dry_run, stop_event=None, ready_event=None):
    """Poll each search on its own randomized schedule until stopped.

    Without a ``stop_event`` the loop runs until the process is interrupted.
    """

    poll_interval_bounds(cfg)
    search_count = len(search_urls)
    now = time.monotonic()
    deadlines = {index: now for index in range(search_count)}
    if ready_event is not None:
        ready_event.set()
    while stop_event is None or not stop_event.is_set():
        search_index = min(deadlines, key=deadlines.get)
        delay = deadlines[search_index] - time.monotonic()
        if delay > 0:
            if stop_event is None:
                time.sleep(delay)
            else:
                stop_event.wait(delay)
                if stop_event.is_set():
                    break

        search_url = search_urls[search_index]
        stats = run_queued_search(
            search_url,
            search_index + 1,
            search_count,
            store,
            dry_run,
        )
        sleep_seconds = next_sleep(cfg)
        deadlines[search_index] = time.monotonic() + sleep_seconds
        log_summary(
            stats,
            search_index + 1,
            search_count,
            search_url,
            sleep_seconds,
        )


def run_poller_process(stop_event, _poller_done_event, once, cfg, search_urls, state_path, ready_event=None):
    """Child-process target that polls independently from LLM work."""

    _ignore_sigint_in_child()
    configure_logging()
    with StateStore(state_path) as store:
        if once:
            if poll_searches_once(search_urls, store, False, stop_event):
                raise SystemExit(1)
            return
        poll_searches_continuously(cfg, search_urls, store, False, stop_event, ready_event)


def openrouter_client_from_config(cfg):
    """Build the worker's OpenRouter client from validated configuration."""

    settings = get_openrouter_settings(cfg)
    system_prompt, rules = load_llm_prompts()
    return OpenRouterClient(
        api_key=settings["openrouter_api_key"],
        model_id=settings["openrouter_model"],
        system_prompt=system_prompt,
        rules=rules,
        web_search_max_results=settings["llm_web_search_max_results"],
        web_search_max_total_results=settings[
            "llm_web_search_max_total_results"
        ],
        web_fetch_max_uses=settings["llm_web_fetch_max_uses"],
        web_fetch_max_content_tokens=settings[
            "llm_web_fetch_max_content_tokens"
        ],
        reasoning_effort=settings["llm_reasoning_effort"],
    )


def process_claimed_job(cfg, store, client, job):
    """Decide and deliver one claimed listing, preserving retryable failures."""

    try:
        should_notify = job.approved
        if should_notify is None:
            if llm_enabled(cfg):
                should_notify = client.decide(job.payload)
                store.record_decision(job.listing_id, should_notify)
            else:
                should_notify = True
        if should_notify:
            notify(
                cfg,
                job.payload,
                already_sent=job.delivered_channels,
                on_sent=lambda channel: store.record_delivery(
                    job.listing_id, channel
                ),
            )
            store.mark_notified(job.listing_id)
            LOGGER.info("listing notified id=%s", job.listing_id)
        else:
            store.mark_rejected(job.listing_id)
            LOGGER.info("listing rejected id=%s", job.listing_id)
        return True
    except Exception as error:
        error_type = type(error).__name__
        store.fail_or_retry(
            job.listing_id,
            error_type,
            max_retries=get_retry_limit(cfg, default=3),
        )
        LOGGER.error(
            "listing processing failed id=%s error_type=%s",
            job.listing_id,
            error_type,
        )
        return False


def run_worker_process(stop_event, poller_done_event, once, cfg, state_path, ready_event=None):
    """Child-process target that drains queued listings and sends notifications."""

    _ignore_sigint_in_child()
    configure_logging()
    with _worker_state_lock(state_path):
        with StateStore(state_path) as store:
            store.recover_claimed_jobs()
            client = openrouter_client_from_config(cfg) if llm_enabled(cfg) else None
            if ready_event is not None:
                ready_event.set()
            while not stop_event.is_set():
                job = store.claim_next()
                if job is None:
                    if once and poller_done_event.is_set() and store.all_terminal():
                        return
                    stop_event.wait(WORKER_IDLE_SECONDS)
                    continue
                process_claimed_job(cfg, store, client, job)


def log_summary(stats, search_number, search_count, search_url, next_poll_seconds):
    """Log a cycle summary without exposing URL query strings or credentials."""

    LOGGER.log(
        logging.WARNING if stats.failures else logging.INFO,
        "polling cycle summary search=%d/%d origin=%s fetched=%d baselined=%d "
        "matched=%d failures=%d next_poll_seconds=%s",
        search_number,
        search_count,
        url_origin(search_url),
        stats.fetched,
        stats.baselined,
        stats.matched,
        stats.failures,
        next_poll_seconds if next_poll_seconds is not None else "none",
    )
