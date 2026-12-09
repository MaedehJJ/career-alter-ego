"""The chat loop: streams answers, runs tools, retries and falls back between models,
and always ends with something useful for the visitor, even when the model is down."""

from __future__ import annotations

import json
import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator

import openai
from openai import OpenAI

from .config import Settings
from .guardrails import check_input, clean_output
from .memory import VisitorMemory, normalise_history, trim_history
from .prompts import build_system_prompt, load_knowledge
from .tools import TOOL_SCHEMAS, ToolRunner

log = logging.getLogger(__name__)

RETRYABLE = (openai.RateLimitError, openai.APIConnectionError, openai.APITimeoutError, openai.InternalServerError)
FATAL = (openai.AuthenticationError, openai.PermissionDeniedError)


class AssistantUnavailable(Exception):
    """No model could produce an answer."""


@dataclass
class ToolCall:
    id: str
    name: str = ""
    arguments: str = ""


@dataclass
class StreamResult:
    content: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


class StreamAccumulator:
    """Builds the full message (text and tool calls) from streamed chunks."""

    def __init__(self) -> None:
        self._text: list[str] = []
        self._calls: dict[int, ToolCall] = {}

    def add(self, chunk: Any) -> str:
        choices = getattr(chunk, "choices", None) or []
        if not choices:
            return ""
        delta = getattr(choices[0], "delta", None)
        if delta is None:
            return ""
        for position, call in enumerate(getattr(delta, "tool_calls", None) or []):
            index = getattr(call, "index", None)
            index = position if index is None else index
            current = self._calls.setdefault(index, ToolCall(id=getattr(call, "id", None) or f"call_{uuid.uuid4().hex[:12]}"))
            function = getattr(call, "function", None)
            if function is not None:
                current.name += getattr(function, "name", None) or ""
                current.arguments += getattr(function, "arguments", None) or ""
        text = getattr(delta, "content", None) or ""
        if text:
            self._text.append(text)
        return text

    def result(self) -> StreamResult:
        calls = [self._calls[i] for i in sorted(self._calls) if self._calls[i].name]
        return StreamResult("".join(self._text), calls)


class Assistant:
    def __init__(self, settings: Settings, client: Any | None = None,
                 sleep: Callable[[float], None] = time.sleep):
        self.settings = settings
        self.knowledge = load_knowledge(settings.knowledge_dir)
        self._sleep = sleep
        self._skip_models: set[str] = set()
        if client is not None:
            self.client = client
        elif settings.api_key:
            # Retries are handled here, per model, so the SDK's own retries are off.
            self.client = OpenAI(api_key=settings.api_key, base_url=settings.base_url,
                                 timeout=settings.request_timeout, max_retries=0)
        else:
            log.error("No LLM_API_KEY or GOOGLE_API_KEY set: the assistant will only show a fallback message.")
            self.client = None

    # Messages shown to visitors when something goes wrong.
    def _unavailable_message(self) -> str:
        return (
            "Sorry, I can't reach my language model right now, so I can't answer properly. "
            f"Please try again in a minute, or email Maede directly at {self.settings.contact_email}."
        )

    def respond(self, message: str, history: list[Any] | None, visitor: VisitorMemory) -> Iterator[str]:
        """Yield the growing answer text, ready to display."""
        check = check_input(message, visitor, self.settings)
        if not check.ok:
            yield check.reply
            return
        if self.client is None:
            yield self._unavailable_message()
            return

        visitor.turns += 1
        past = trim_history(normalise_history(history), self.settings.history_char_budget)
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": build_system_prompt(self.knowledge, visitor)},
            *past,
            {"role": "user", "content": check.text},
        ]
        tools = ToolRunner(self.settings, visitor)
        shown = ""
        needs_gap = False

        for round_number in range(self.settings.max_tool_rounds + 1):
            allow_tools = round_number < self.settings.max_tool_rounds
            result: StreamResult | None = None
            try:
                for kind, payload in self._stream(messages, allow_tools):
                    if kind == "text":
                        if needs_gap and shown and not shown.endswith("\n"):
                            shown += "\n\n"
                        needs_gap = False
                        shown += payload
                        yield clean_output(shown)
                    else:
                        result = payload
            except AssistantUnavailable:
                if shown.strip():
                    yield clean_output(shown) + "\n\n_(My connection dropped before I finished. Feel free to ask again.)_"
                else:
                    yield self._unavailable_message()
                return

            assert result is not None
            if not result.tool_calls:
                if not shown.strip():
                    yield ("I'm not sure how to answer that one. Could you rephrase it, or ask about "
                           "Maede's projects, experience or how she works?")
                return

            messages.append({
                "role": "assistant",
                "content": result.content or None,
                "tool_calls": [
                    {"id": c.id, "type": "function", "function": {"name": c.name, "arguments": c.arguments or "{}"}}
                    for c in result.tool_calls
                ],
            })
            for call in result.tool_calls:
                outcome = tools.run(call.name, call.arguments)
                log.info("Tool %s -> %s", call.name, outcome)
                messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(outcome)})
            needs_gap = True

    def _models(self) -> list[str]:
        models = [m for m in self.settings.models if m not in self._skip_models]
        return models or list(self.settings.models)

    def _stream(self, messages: list[dict[str, Any]], allow_tools: bool) -> Iterator[tuple[str, Any]]:
        """Yield ("text", str) chunks, then ("done", StreamResult). Tries each model in turn."""
        last_error: Exception | None = None
        for model in self._models():
            for attempt in range(self.settings.max_retries + 1):
                started = False
                try:
                    kwargs: dict[str, Any] = {"model": model, "messages": messages, "stream": True, "temperature": 0.4}
                    if allow_tools:
                        kwargs["tools"] = TOOL_SCHEMAS
                    accumulator = StreamAccumulator()
                    for chunk in self.client.chat.completions.create(**kwargs):
                        text = accumulator.add(chunk)
                        if text:
                            started = True
                            yield "text", text
                    yield "done", accumulator.result()
                    return
                except openai.NotFoundError as exc:
                    log.warning("Model %s not available (%s); skipping it from now on.", model, exc)
                    self._skip_models.add(model)
                    last_error = exc
                    break
                except FATAL as exc:
                    log.error("LLM credentials rejected: %s", exc)
                    raise AssistantUnavailable from exc
                except RETRYABLE as exc:
                    last_error = exc
                    if started:
                        raise AssistantUnavailable from exc
                    if attempt < self.settings.max_retries:
                        delay = 1.5 * (2 ** attempt)
                        log.warning("Model %s failed (%s); retrying in %.1fs.", model, type(exc).__name__, delay)
                        self._sleep(delay)
                        continue
                    log.warning("Model %s kept failing; trying the next model.", model)
                    break
                except openai.APIError as exc:
                    last_error = exc
                    if started:
                        raise AssistantUnavailable from exc
                    log.warning("Model %s returned an error (%s); trying the next model.", model, exc)
                    break
        log.error("All models failed. Last error: %s", last_error)
        raise AssistantUnavailable from last_error
