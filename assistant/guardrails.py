"""Checks before a message reaches the model, and clean-up of what comes back."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .config import Settings
from .memory import VisitorMemory

PHONE_RE = re.compile(r"(?<![\w.])\+?\d[\d\s().-]{8,}\d(?![\w.])")


@dataclass
class InputCheck:
    ok: bool
    text: str = ""
    reply: str = ""


def check_input(message: str, visitor: VisitorMemory, settings: Settings) -> InputCheck:
    text = (message or "").strip()
    if not text:
        return InputCheck(False, reply="Ask me anything about Maede's work, projects or how she approaches problems.")
    if len(text) > settings.max_message_chars:
        return InputCheck(
            False,
            reply=(
                f"That message is a bit long for me (over {settings.max_message_chars} characters). "
                "Could you shorten it or ask one thing at a time?"
            ),
        )
    if visitor.turns >= settings.max_turns_per_session:
        return InputCheck(
            False,
            reply=(
                "We've covered a lot in this conversation, so I'll stop here. "
                f"For anything else, Maede is happy to hear from you at {settings.contact_email}. "
                "Refresh the page to start a new chat."
            ),
        )
    return InputCheck(True, text=text)


def clean_output(text: str) -> str:
    """House style and privacy: no em dashes, no phone numbers."""
    text = text.replace(" — ", ", ").replace("—", ", ")
    return PHONE_RE.sub(_redact_phone, text)


def _redact_phone(match: re.Match[str]) -> str:
    digits = sum(ch.isdigit() for ch in match.group(0))
    return "[number removed]" if digits >= 9 else match.group(0)
