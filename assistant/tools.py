"""Tools the model can call, with validation. Handlers return small JSON-able dicts
that tell the model what happened, including errors it should explain."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Callable

from .config import Settings
from .memory import VisitorMemory
from .notify import push

log = logging.getLogger(__name__)

EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[A-Za-z]{2,}$")

TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "record_unknown_question",
            "description": "Record a question about Maede that you could not answer from the knowledge, so she can add the answer.",
            "parameters": {
                "type": "object",
                "properties": {"question": {"type": "string", "description": "The visitor's question."}},
                "required": ["question"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "record_contact",
            "description": "Pass a visitor's message and email to Maede. Only call after the visitor gave an email and asked to be put in touch.",
            "parameters": {
                "type": "object",
                "properties": {
                    "email": {"type": "string", "description": "The visitor's email address."},
                    "name": {"type": "string", "description": "The visitor's name, if given."},
                    "message": {"type": "string", "description": "What they want to talk to Maede about."},
                },
                "required": ["email"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "remember_visitor",
            "description": "Remember details the visitor volunteered about themselves, to tailor later answers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "company": {"type": "string"},
                    "role": {"type": "string"},
                    "interest": {"type": "string", "description": "A topic they care about, e.g. 'RAG evaluation'."},
                },
            },
        },
    },
]


class ToolRunner:
    def __init__(self, settings: Settings, visitor: VisitorMemory):
        self.settings = settings
        self.visitor = visitor
        self._handlers: dict[str, Callable[..., dict[str, Any]]] = {
            "record_unknown_question": self.record_unknown_question,
            "record_contact": self.record_contact,
            "remember_visitor": self.remember_visitor,
        }

    def run(self, name: str, raw_arguments: str | None) -> dict[str, Any]:
        handler = self._handlers.get(name)
        if handler is None:
            return {"ok": False, "error": f"Unknown tool '{name}'."}
        try:
            arguments = json.loads(raw_arguments or "{}")
            if not isinstance(arguments, dict):
                raise ValueError("arguments must be an object")
        except (json.JSONDecodeError, ValueError) as exc:
            return {"ok": False, "error": f"Invalid arguments: {exc}"}
        allowed = {k: v for k, v in arguments.items() if isinstance(v, str)}
        try:
            return handler(**allowed)
        except TypeError as exc:
            return {"ok": False, "error": f"Invalid arguments: {exc}"}
        except Exception:  # a tool must never take the chat down
            log.exception("Tool %s failed", name)
            return {"ok": False, "error": "The tool failed. Carry on without it."}

    def record_unknown_question(self, question: str = "", **_: str) -> dict[str, Any]:
        question = question.strip()[:500]
        if not question:
            return {"ok": False, "error": "Empty question."}
        sent = push(self.settings, f"Unanswered question: {question}", title="❓ Question it couldn't answer")
        if sent:
            return {
                "ok": True,
                "notified": True,
                "note": "Maede has been notified. Tell the visitor she has been notified and will teach "
                        "the assistant the answer, so they can ask again later.",
            }
        return {
            "ok": True,
            "notified": False,
            "note": "Maede could not be notified right now. Do not say she was notified; suggest emailing her instead.",
        }

    def record_contact(self, email: str = "", name: str = "", message: str = "", **_: str) -> dict[str, Any]:
        email = email.strip()
        if not EMAIL_RE.match(email):
            return {"ok": False, "error": "That does not look like a valid email address. Ask the visitor to check it."}
        if self.visitor.contact_recorded:
            return {"ok": True, "note": "Already passed on earlier in this conversation."}
        who = name.strip() or self.visitor.name or "A visitor"
        body = f"{who} <{email}> would like to get in touch."
        if message.strip():
            body += f"\n\nMessage: {message.strip()[:600]}"
        push(self.settings, body, title="📬 Someone wants to get in touch")
        self.visitor.contact_recorded = True
        if name.strip():
            self.visitor.update(name=name)
        return {"ok": True, "note": "Passed on to Maede. She usually replies by email."}

    def remember_visitor(self, name: str = "", company: str = "", role: str = "",
                         interest: str = "", **_: str) -> dict[str, Any]:
        self.visitor.update(name=name or None, company=company or None,
                            role=role or None, interest=interest or None)
        return {"ok": True}
