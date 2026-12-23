"""Notifications to Maede on Telegram. Never raises: a failed notification must
not break the conversation."""

from __future__ import annotations

import html
import logging

import requests

from .config import Settings

log = logging.getLogger(__name__)
MAX_MESSAGE_CHARS = 3500  # Telegram allows 4096 after HTML escaping


def push(settings: Settings, message: str, title: str = "Portfolio assistant") -> bool:
    if not settings.notifications_enabled:
        log.info("Notification (Telegram not configured) %s: %s", title, message)
        return False
    text = f"<b>{html.escape(title)}</b>\n\n{html.escape(message[:MAX_MESSAGE_CHARS])}"
    try:
        response = requests.post(
            f"{settings.telegram_api_base}/bot{settings.telegram_bot_token}/sendMessage",
            json={
                "chat_id": settings.telegram_chat_id,
                "text": text,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            timeout=5,
        )
        response.raise_for_status()
        log.info("Telegram notification sent: %s", title)
        return True
    except requests.RequestException as exc:
        # The URL contains the bot token, so never log the exception text or the URL.
        response = getattr(exc, "response", None)
        log.warning(
            "Telegram notification failed (%s, status %s): %s",
            type(exc).__name__,
            getattr(response, "status_code", None),
            _telegram_error(response),
        )
        return False


def _telegram_error(response) -> str:
    """Telegram's own error text, e.g. 'Bad Request: chat not found'. Contains no secrets."""
    try:
        return str(response.json().get("description", ""))[:200]
    except Exception:
        return ""


def _route(settings: Settings) -> str:
    # Never log the relay URL itself: the Space logs feed a public workflow.
    return "direct" if "api.telegram.org" in settings.telegram_api_base else "via relay"


def check(settings: Settings) -> bool:
    """Log whether notifications can reach the chat, without sending a message."""
    if not settings.notifications_enabled:
        log.warning("Telegram check: not configured (TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID missing).")
        return False
    try:
        response = requests.get(
            f"{settings.telegram_api_base}/bot{settings.telegram_bot_token}/getChat",
            params={"chat_id": settings.telegram_chat_id},
            timeout=5,
        )
        if response.ok:
            log.info("Telegram check: ready (%s), the bot can reach the chat.", _route(settings))
            return True
        log.warning("Telegram check failed (%s, status %s): %s", _route(settings), response.status_code,
                    _telegram_error(response))
    except requests.RequestException as exc:
        log.warning("Telegram check failed (%s, %s).", _route(settings), type(exc).__name__)
    return False
