"""Telegram Bot API notification delivery."""

from curl_cffi import requests

from .formatting import listing_text


def notify(cfg, item):
    """Send one listing to the configured Telegram chat."""

    text = listing_text(item)
    endpoint = f"https://api.telegram.org/bot{cfg['telegram_bot_token']}/sendMessage"
    response = requests.post(
        endpoint,
        json={"chat_id": cfg["telegram_chat_id"], "text": text},
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError("Telegram rejected the notification request")
