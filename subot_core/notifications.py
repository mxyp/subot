"""Dispatch listing notifications to configured delivery channels."""

from . import ntfy, telegram
from .config import get_notification_channels


def notify(cfg, item, already_sent=(), on_sent=None):
    """Send a listing through every selected channel in configured order.

    Channels in ``already_sent`` are skipped, and ``on_sent(channel)`` runs
    after each successful delivery, so a retry after a partial failure only
    reaches the channels that have not received the listing yet.
    """

    senders = {
        "ntfy": ntfy.notify,
        "telegram": telegram.notify,
    }
    for channel in get_notification_channels(cfg):
        if channel in already_sent:
            continue
        senders[channel](cfg, item)
        if on_sent is not None:
            on_sent(channel)
