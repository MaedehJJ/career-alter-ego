---
title: career-alter-ego-agent
app_file: app.py
sdk: gradio
sdk_version: 6.33.0
python_version: 3.12
---

# Maede's AI assistant

The chat assistant embedded on [majj.ir](https://majj.ir). It answers questions about Maede Jalali's
work, projects and approach, grounded only in [`knowledge/maede.md`](knowledge/maede.md).

## How it works

- **Grounded answers.** The system prompt (`assistant/prompts.py`) holds the voice and rules; the
  knowledge base is the only source of facts. Unknown questions are logged so the knowledge can grow.
- **Memory.** Chat history is trimmed to a budget so long chats keep working, and details a visitor
  shares (name, company, interests) are remembered for the session to tailor answers.
- **Tools.** `record_unknown_question`, `record_contact` (validated email, once per chat) and
  `remember_visitor`. Notifications go to Pushover.
- **Reliability.** Streaming answers, retries with backoff, automatic fallback through a list of
  models (a retired model is skipped), a cap on tool rounds, and a friendly message with Maede's email
  whenever something fails. Visitors never see a stack trace.
- **Guardrails.** Message length and per-session limits, prompt-injection rules, topics to decline,
  and output clean-up (no em dashes, no phone numbers).
- **Feedback.** A thumbs-down sends the answer to Maede's phone.
- **UI.** Warm dark theme matching the website, full-height layout, tappable starter questions,
  16px input (no iOS zoom) and reduced-motion support.

## Configuration (Space secrets)

| Variable | Purpose |
|---|---|
| `GOOGLE_API_KEY` (or `LLM_API_KEY`) | Model API key. Required. |
| `LLM_MODELS` | Optional comma-separated model list, tried in order. |
| `LLM_BASE_URL` | Optional OpenAI-compatible endpoint (defaults to Gemini). |
| `PUSHOVER_TOKEN`, `PUSHOVER_USER` | Optional notifications. |

## Updating what it knows

Edit `knowledge/maede.md`. Keep it factual; the assistant will not say anything that is not in it.

## Development

```bash
uv sync
uv run pytest
uv run python app.py
```
