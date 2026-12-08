"""Notifications to Maede on Telegram. Never raises: a failed notification must
not break the conversation."""

from __future__ import annotations

import html
import logging

import requests

from .config import Settings

log = logging.getLogger(__name__)
TELEGRAM_API = "https://api.telegram.org"
MAX_MESSAGE_CHARS = 3500  # Telegram allows 4096 after HTML escaping


def push(settings: Settings, message: str, title: str = "Portfolio assistant") -> bool:
    if not settings.notifications_enabled:
        log.info("Notification (Telegram not configured) %s: %s", title, message)
        return False
    text = f"<b>{html.escape(title)}</b>\n\n{html.escape(message[:MAX_MESSAGE_CHARS])}"
    try:
        response = requests.post(
            f"{TELEGRAM_API}/bot{settings.telegram_bot_token}/sendMessage",
            json={
                "chat_id": settings.telegram_chat_id,
                "text": text,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            timeout=5,
        )
        response.raise_for_status()
        return True
    except requests.RequestException as exc:
        # The URL contains the bot token, so log only the status, never the exception text.
        status = getattr(getattr(exc, "response", None), "status_code", None)
        log.warning("Telegram notification failed (%s, status %s)", type(exc).__name__, status)
        return False
