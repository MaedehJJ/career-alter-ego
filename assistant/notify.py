"""Push notifications to Maede's phone via Pushover. Never raises: a failed
notification must not break the conversation."""

from __future__ import annotations

import logging

import requests

from .config import Settings

log = logging.getLogger(__name__)
PUSHOVER_URL = "https://api.pushover.net/1/messages.json"


def push(settings: Settings, message: str, title: str = "Portfolio assistant") -> bool:
    if not settings.notifications_enabled:
        log.info("Notification (Pushover not configured): %s", message)
        return False
    try:
        response = requests.post(
            PUSHOVER_URL,
            data={
                "token": settings.pushover_token,
                "user": settings.pushover_user,
                "title": title,
                "message": message[:1000],
            },
            timeout=5,
        )
        response.raise_for_status()
        return True
    except requests.RequestException as exc:
        log.warning("Pushover notification failed: %s", exc)
        return False
