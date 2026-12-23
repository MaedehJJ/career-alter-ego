"""Settings from environment variables, with defaults that work on Hugging Face Spaces."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(override=False)

ROOT = Path(__file__).resolve().parent.parent

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
# Tried in order. A model that no longer exists is skipped automatically, so the
# assistant keeps working when Google retires a model.
DEFAULT_MODELS = ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash-lite")


def _split(value: str | None) -> tuple[str, ...]:
    return tuple(part.strip() for part in (value or "").split(",") if part.strip())


@dataclass(frozen=True)
class Settings:
    api_key: str | None
    base_url: str
    models: tuple[str, ...]
    request_timeout: float = 30.0
    max_retries: int = 2
    max_tool_rounds: int = 4
    max_message_chars: int = 2000
    max_turns_per_session: int = 40
    history_char_budget: int = 24_000
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    # Hugging Face Spaces cannot reach api.telegram.org; point this at a relay (see relay/).
    telegram_api_base: str = "https://api.telegram.org"
    contact_email: str = "maede.jalali.j@gmail.com"
    knowledge_dir: Path = field(default=ROOT / "knowledge")

    @property
    def notifications_enabled(self) -> bool:
        return bool(self.telegram_bot_token and self.telegram_chat_id)


def load_settings() -> Settings:
    return Settings(
        # LLM_API_KEY wins; GOOGLE_API_KEY keeps the Space's existing secret working.
        api_key=os.getenv("LLM_API_KEY") or os.getenv("GOOGLE_API_KEY"),
        base_url=os.getenv("LLM_BASE_URL", GEMINI_BASE_URL),
        models=_split(os.getenv("LLM_MODELS")) or DEFAULT_MODELS,
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN"),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID"),
        telegram_api_base=(os.getenv("TELEGRAM_API_BASE") or "https://api.telegram.org").strip().rstrip("/"),
    )
