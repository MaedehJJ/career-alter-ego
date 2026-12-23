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
  `remember_visitor`. Notifications go to Maede on Telegram.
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
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | Optional Telegram notifications (see below). |
| `TELEGRAM_API_BASE` | URL of the Telegram relay. Needed on Hugging Face, which blocks api.telegram.org. |

## Telegram notifications

1. In Telegram, message **@BotFather**, send `/newbot`, and follow the steps. Copy the token it gives you.
2. Open a chat with your new bot and send it any message (bots can only message people who wrote first).
3. Find your chat ID: `TELEGRAM_BOT_TOKEN=... uv run python -m assistant.telegram_setup`
   (prints the ID and sends a test message).
4. Add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` as secrets in the Space settings.
5. Hugging Face Spaces cannot reach api.telegram.org, so messages go through a small
   Cloudflare Worker (`relay/telegram-worker.js`):
   - In the Cloudflare dashboard: Workers & Pages > Create > Worker, deploy the starter, then
     Edit code, replace everything with `relay/telegram-worker.js`, and Deploy.
   - In the Worker's Settings > Variables, add `ALLOWED_BOT_ID`: the digits before the colon
     in your bot token. This stops anyone else's bot using the relay.
   - Add a Space secret `TELEGRAM_API_BASE` with the Worker URL, e.g.
     `https://telegram-relay.yourname.workers.dev`, then restart the Space.

## Updating what it knows

Edit `knowledge/maede.md`. Keep it factual; the assistant will not say anything that is not in it.

## Development

```bash
uv sync
uv run pytest
uv run python app.py
```

## Deployment

Every push to `main` runs the tests and, if they pass, uploads the app to the Space with GitHub Actions (`.github/workflows/deploy-space.yml`). The job removes files the app no longer uses and waits until the Space reports it is running.

One-time setup in the GitHub repo, under Settings > Secrets and variables > Actions:

- Secret `HF_TOKEN`: a Hugging Face token with write access.
- Variable `HF_SPACE_ID` (optional): the Space id, if it is not `themajesticmj/career-alter-ego-agent`.

To redeploy without a code change, run the workflow from the Actions tab.
