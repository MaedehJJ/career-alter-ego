"""One-off helper: find your Telegram chat ID and send a test message.

Usage: message your bot first, then run
    TELEGRAM_BOT_TOKEN=123:abc python -m assistant.telegram_setup
"""

from __future__ import annotations

import os
import sys

import requests

TELEGRAM_API = "https://api.telegram.org"  # run locally, not on the Space


def main() -> int:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("Set TELEGRAM_BOT_TOKEN first (from @BotFather).")
        return 1
    updates = requests.get(f"{TELEGRAM_API}/bot{token}/getUpdates", timeout=10).json()
    if not updates.get("ok"):
        print("Telegram rejected the token. Check it and try again.")
        return 1
    chats = {
        str(u["message"]["chat"]["id"]): u["message"]["chat"].get("first_name", "")
        for u in updates.get("result", []) if "message" in u
    }
    if not chats:
        print("No messages yet. Open your bot in Telegram, send it any message, then run this again.")
        return 1
    for chat_id, name in chats.items():
        print(f"TELEGRAM_CHAT_ID={chat_id}  ({name})")
        requests.post(f"{TELEGRAM_API}/bot{token}/sendMessage",
                      json={"chat_id": chat_id, "text": "✅ Portfolio assistant notifications are set up."}, timeout=10)
    print("A test message was sent. Add both values as secrets in your Hugging Face Space.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
