"""Conversation memory.

Two layers:
- Short-term: the chat history, normalised from Gradio's format and trimmed to a
  character budget so long chats never overflow the model's context.
- Visitor memory: small facts the visitor shares (name, company, role, interests),
  kept for the session and fed back into the system prompt so answers stay personal.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

MAX_FIELD_CHARS = 120
MAX_INTERESTS = 5


@dataclass
class VisitorMemory:
    name: str | None = None
    company: str | None = None
    role: str | None = None
    interests: list[str] = field(default_factory=list)
    contact_recorded: bool = False
    turns: int = 0

    def is_empty(self) -> bool:
        return not (self.name or self.company or self.role or self.interests or self.contact_recorded)

    def update(self, name: str | None = None, company: str | None = None,
               role: str | None = None, interest: str | None = None) -> None:
        if name:
            self.name = _clean(name)
        if company:
            self.company = _clean(company)
        if role:
            self.role = _clean(role)
        if interest:
            item = _clean(interest)
            if item and item.lower() not in (i.lower() for i in self.interests):
                self.interests = (self.interests + [item])[-MAX_INTERESTS:]

    def describe(self) -> str:
        lines = []
        if self.name:
            lines.append(f"- Name: {self.name}")
        if self.company:
            lines.append(f"- Company: {self.company}")
        if self.role:
            lines.append(f"- Role: {self.role}")
        if self.interests:
            lines.append(f"- Interested in: {', '.join(self.interests)}")
        if self.contact_recorded:
            lines.append("- Already left their contact details. Do not ask again.")
        return "\n".join(lines)


def _clean(value: str) -> str:
    return " ".join(str(value).split())[:MAX_FIELD_CHARS]


def message_text(content: Any) -> str:
    """Gradio messages may hold a string, a list of parts, or a file/component dict."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        if content.get("type") == "text":
            return str(content.get("text", ""))
        return ""
    if isinstance(content, (list, tuple)):
        return "\n".join(t for t in (message_text(part) for part in content) if t)
    return str(content)


def normalise_history(history: list[Any] | None) -> list[dict[str, str]]:
    """Convert Gradio history to OpenAI-style user/assistant messages, dropping anything else."""
    messages: list[dict[str, str]] = []
    for item in history or []:
        if isinstance(item, dict):
            role, content = item.get("role"), item.get("content")
        else:
            role, content = getattr(item, "role", None), getattr(item, "content", None)
        text = message_text(content).strip()
        if role in ("user", "assistant") and text:
            messages.append({"role": role, "content": text})
    return messages


def trim_history(messages: list[dict[str, str]], char_budget: int) -> list[dict[str, str]]:
    """Keep the most recent messages that fit the budget, starting on a user turn."""
    kept: list[dict[str, str]] = []
    used = 0
    for message in reversed(messages):
        size = len(message["content"])
        if kept and used + size > char_budget:
            break
        kept.append(message)
        used += size
    kept.reverse()
    while kept and kept[0]["role"] != "user":
        kept.pop(0)
    return kept
