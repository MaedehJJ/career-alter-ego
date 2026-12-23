"""Behaviour tests for the chat loop, tools, memory and guardrails, using a fake model."""

from __future__ import annotations

import json
from dataclasses import replace
from types import SimpleNamespace as NS

import httpx
import openai
import pytest

from assistant.agent import Assistant
from assistant.config import load_settings
from assistant.guardrails import clean_output
from assistant.memory import VisitorMemory, normalise_history, trim_history
from assistant.prompts import build_system_prompt
from assistant.tools import ToolRunner


# ---- fake OpenAI-compatible client ------------------------------------------------------

def text_chunks(*parts):
    return [NS(choices=[NS(delta=NS(content=p, tool_calls=None))]) for p in parts]


def tool_chunks(name, arguments, call_id="call_1"):
    half = len(arguments) // 2
    return [
        NS(choices=[NS(delta=NS(content=None, tool_calls=[NS(index=0, id=call_id, function=NS(name=name, arguments=arguments[:half]))]))]),
        NS(choices=[NS(delta=NS(content=None, tool_calls=[NS(index=0, id=None, function=NS(name=None, arguments=arguments[half:]))]))]),
        NS(choices=[]),  # usage-only chunk
    ]


def api_error(cls, status):
    request = httpx.Request("POST", "https://example.test")
    if cls is openai.APIConnectionError:
        return cls(request=request)
    return cls("boom", response=httpx.Response(status, request=request), body=None)


class FakeClient:
    """Each call to create() pops the next scripted outcome: a list of chunks or an exception."""

    def __init__(self, *script):
        self.script = list(script)
        self.calls = []
        self.chat = NS(completions=NS(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        outcome = self.script.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return iter(outcome)


@pytest.fixture
def settings(monkeypatch):
    for var in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID", "LLM_MODELS"):
        monkeypatch.delenv(var, raising=False)
    return replace(load_settings(), api_key="test", models=("model-a", "model-b"))


def run(assistant, message="Hi", history=None, visitor=None):
    outputs = list(assistant.respond(message, history or [], visitor or VisitorMemory()))
    return outputs[-1], outputs


# ---- the chat loop ----------------------------------------------------------------------

def test_streams_text(settings):
    client = FakeClient(text_chunks("Maede leads ", "evaluation work."))
    final, outputs = run(Assistant(settings, client=client))
    assert final == "Maede leads evaluation work."
    assert outputs[0] == "Maede leads "  # streamed, not all at once
    assert client.calls[0]["model"] == "model-a"
    assert client.calls[0]["messages"][0]["role"] == "system"


def test_runs_tool_then_answers(settings):
    client = FakeClient(
        tool_chunks("remember_visitor", json.dumps({"name": "Sam", "company": "Acme"})),
        text_chunks("Nice to meet you, Sam."),
    )
    visitor = VisitorMemory()
    final, _ = run(Assistant(settings, client=client), "I'm Sam from Acme", visitor=visitor)
    assert final == "Nice to meet you, Sam."
    assert visitor.name == "Sam" and visitor.company == "Acme"
    second = client.calls[1]["messages"]
    assert second[-2]["tool_calls"][0]["function"]["name"] == "remember_visitor"
    assert second[-1] == {"role": "tool", "tool_call_id": "call_1", "content": json.dumps({"ok": True})}


def test_visitor_memory_reaches_next_prompt(settings):
    visitor = VisitorMemory(name="Sam", interests=["RAG evaluation"])
    client = FakeClient(text_chunks("Sure."))
    run(Assistant(settings, client=client), visitor=visitor)
    system = client.calls[0]["messages"][0]["content"]
    assert "Name: Sam" in system and "RAG evaluation" in system


def test_tool_rounds_are_capped(settings):
    settings = replace(settings, max_tool_rounds=2)
    loop = tool_chunks("record_unknown_question", '{"question": "x"}')
    client = FakeClient(loop, loop, text_chunks("Done."))
    final, _ = run(Assistant(settings, client=client))
    assert final == "Done."
    assert "tools" not in client.calls[2]  # last round cannot call tools


def test_retries_then_succeeds(settings):
    sleeps = []
    client = FakeClient(api_error(openai.RateLimitError, 429), text_chunks("OK"))
    final, _ = run(Assistant(settings, client=client, sleep=sleeps.append))
    assert final == "OK" and sleeps == [1.5]


def test_falls_back_when_model_is_retired(settings):
    client = FakeClient(api_error(openai.NotFoundError, 404), text_chunks("From B"), text_chunks("Again B"))
    assistant = Assistant(settings, client=client)
    assert run(assistant)[0] == "From B"
    assert [c["model"] for c in client.calls] == ["model-a", "model-b"]
    run(assistant)  # the retired model is not tried again
    assert client.calls[2]["model"] == "model-b"


def test_friendly_message_when_everything_fails(settings):
    errors = [api_error(openai.APIConnectionError, 0) for _ in range(6)]
    final, _ = run(Assistant(settings, client=FakeClient(*errors), sleep=lambda _: None))
    assert "can't reach" in final and settings.contact_email in final


def test_bad_key_fails_fast(settings):
    client = FakeClient(api_error(openai.AuthenticationError, 401))
    final, _ = run(Assistant(settings, client=client))
    assert settings.contact_email in final and len(client.calls) == 1


def test_no_api_key(settings):
    final, _ = run(Assistant(replace(settings, api_key=None)))
    assert settings.contact_email in final


def test_empty_model_answer_gets_fallback_text(settings):
    final, _ = run(Assistant(settings, client=FakeClient(text_chunks(""))))
    assert "rephrase" in final


# ---- guardrails -------------------------------------------------------------------------

def test_rejects_long_and_empty_messages(settings):
    client = FakeClient()
    assistant = Assistant(settings, client=client)
    assert "long" in run(assistant, "x" * 5000)[0]
    assert "Ask me anything" in run(assistant, "   ")[0]
    assert client.calls == []


def test_session_turn_limit(settings):
    client = FakeClient()
    final, _ = run(Assistant(settings, client=client), visitor=VisitorMemory(turns=settings.max_turns_per_session))
    assert "Refresh the page" in final and client.calls == []


def test_clean_output():
    assert clean_output("Evals — always") == "Evals, always"
    assert clean_output("Call +31 6 1234 5678 now") == "Call [number removed] now"
    assert clean_output("Apr 2022 – Apr 2023, 1,000 leads, 2020 - 2022") == "Apr 2022 – Apr 2023, 1,000 leads, 2020 - 2022"


# ---- tools ------------------------------------------------------------------------------

def test_contact_requires_valid_email(settings):
    runner = ToolRunner(settings, VisitorMemory())
    assert runner.run("record_contact", '{"email": "nope"}')["ok"] is False
    assert runner.run("record_contact", '{"email": "a@b.co", "message": "Talk?"}')["ok"] is True
    assert runner.visitor.contact_recorded
    assert "Already" in runner.run("record_contact", '{"email": "a@b.co"}')["note"]


def test_tool_errors_are_contained(settings):
    runner = ToolRunner(settings, VisitorMemory())
    assert runner.run("nope", "{}")["ok"] is False
    assert runner.run("record_unknown_question", "{not json")["ok"] is False
    assert runner.run("record_unknown_question", "[]")["ok"] is False


# ---- memory and prompt ------------------------------------------------------------------

def test_normalise_history_handles_gradio_shapes():
    history = [
        {"role": "user", "content": [{"type": "text", "text": "Hi"}]},
        {"role": "assistant", "content": "Hello"},
        {"role": "assistant", "content": {"type": "file", "path": "x.png"}},
        {"role": "system", "content": "ignored"},
    ]
    assert normalise_history(history) == [{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello"}]


def test_trim_history_keeps_recent_and_starts_with_user():
    messages = [{"role": r, "content": "x" * 10} for r in ("user", "assistant") * 5]
    trimmed = trim_history(messages, char_budget=35)
    assert len(trimmed) == 2 and trimmed[0]["role"] == "user"


def test_prompt_is_grounded(settings):
    assistant = Assistant(settings, client=FakeClient())
    prompt = build_system_prompt(assistant.knowledge)
    assert "Rabobank" in prompt and "ResGen" in prompt
    assert "Never use em dashes" in prompt
    assert "—" not in assistant.knowledge


# ---- notifications ----------------------------------------------------------------------

def test_telegram_notification(settings, monkeypatch):
    from assistant import notify

    sent = {}

    def fake_post(url, json, timeout):
        sent.update(url=url, body=json)
        return NS(raise_for_status=lambda: None)

    monkeypatch.setattr(notify.requests, "post", fake_post)
    configured = replace(settings, telegram_bot_token="123:abc", telegram_chat_id="42")
    assert notify.push(configured, "Ask <b>me</b> & more", title="New contact") is True
    assert sent["url"].endswith("/bot123:abc/sendMessage")
    assert sent["body"]["chat_id"] == "42"
    assert sent["body"]["text"] == "<b>New contact</b>\n\nAsk &lt;b&gt;me&lt;/b&gt; &amp; more"


def test_notification_failures_are_swallowed(settings, monkeypatch):
    from assistant import notify

    def broken_post(*args, **kwargs):
        raise notify.requests.ConnectionError("https://api.telegram.org/bot123:abc/sendMessage")

    monkeypatch.setattr(notify.requests, "post", broken_post)
    configured = replace(settings, telegram_bot_token="123:abc", telegram_chat_id="42")
    assert notify.push(configured, "hi") is False
    assert notify.push(settings, "not configured") is False


# --- deploy script -----------------------------------------------------------

def _load_deploy():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / ".github" / "scripts" / "deploy_space.py"
    spec = importlib.util.spec_from_file_location("deploy_space", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeSpaceApi:
    def __init__(self, stages):
        self.stages = list(stages)

    def get_space_runtime(self, _space_id):
        from types import SimpleNamespace

        stage = self.stages.pop(0) if len(self.stages) > 1 else self.stages[0]
        return SimpleNamespace(stage=stage)


def test_deploy_waits_until_running():
    deploy = _load_deploy()
    api = _FakeSpaceApi(["BUILDING", "APP_STARTING", "RUNNING"])
    assert deploy.wait_until_running(api, "x/y", sleep=lambda _s: None) == "RUNNING"


def test_deploy_fails_on_build_error():
    import pytest

    deploy = _load_deploy()
    api = _FakeSpaceApi(["BUILDING", "BUILD_ERROR"])
    with pytest.raises(RuntimeError, match="BUILD_ERROR"):
        deploy.wait_until_running(api, "x/y", sleep=lambda _s: None)


def test_deploy_times_out():
    import pytest

    deploy = _load_deploy()
    api = _FakeSpaceApi(["BUILDING"])
    with pytest.raises(TimeoutError):
        deploy.wait_until_running(api, "x/y", timeout=0, sleep=lambda _s: None)


def test_telegram_check_logs_telegram_reason_without_token(settings, monkeypatch, caplog):
    import logging

    from assistant import notify

    def fake_get(url, params, timeout):
        return NS(ok=False, status_code=400, json=lambda: {"ok": False, "description": "Bad Request: chat not found"})

    monkeypatch.setattr(notify.requests, "get", fake_get)
    configured = replace(settings, telegram_bot_token="123:secret", telegram_chat_id="42")
    with caplog.at_level(logging.INFO):
        assert notify.check(configured) is False
        assert notify.check(settings) is False
    assert "chat not found" in caplog.text
    assert "not configured" in caplog.text
    assert "secret" not in caplog.text

    monkeypatch.setattr(notify.requests, "get", lambda url, params, timeout: NS(ok=True))
    assert notify.check(configured) is True
def test_unknown_question_note_depends_on_notification(settings, monkeypatch):
    from assistant import tools as tools_module

    runner = tools_module.ToolRunner(settings, VisitorMemory())
    monkeypatch.setattr(tools_module, "push", lambda *a, **k: True)
    sent = runner.run("record_unknown_question", '{"question": "Favourite film?"}')
    assert sent["notified"] is True and "teach" in sent["note"]
    monkeypatch.setattr(tools_module, "push", lambda *a, **k: False)
    failed = runner.run("record_unknown_question", '{"question": "Favourite film?"}')
    assert failed["notified"] is False and "Do not say she was notified" in failed["note"]


def test_telegram_uses_relay_base(settings, monkeypatch):
    from assistant import notify

    sent = {}
    monkeypatch.setattr(notify.requests, "post",
                        lambda url, json, timeout: sent.update(url=url) or NS(raise_for_status=lambda: None))
    relayed = replace(settings, telegram_bot_token="123:abc", telegram_chat_id="42",
                      telegram_api_base="https://relay.example.workers.dev")
    assert notify.push(relayed, "hi") is True
    assert sent["url"] == "https://relay.example.workers.dev/bot123:abc/sendMessage"
