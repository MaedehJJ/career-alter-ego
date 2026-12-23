"""Print the Space's stage and the assistant's status lines from its run logs."""

from __future__ import annotations

import json
import os
import re
import sys
import time

import requests
from huggingface_hub import HfApi

# Only lines written by the assistant about its own health. Nothing a visitor typed.
KEEP = re.compile(
    r"Telegram (check|notification)|Tool (record_unknown_question|record_contact)|"
    r"Model .* (not available|failed|kept failing|returned an error)|All models failed|"
    r"credentials rejected|No LLM_API_KEY"
)


def main() -> int:
    token = os.environ.get("HF_TOKEN", "").strip()
    space_id = os.environ.get("SPACE_ID", "").strip()
    if not token:
        print("::error::HF_TOKEN secret is missing.")
        return 1

    stage = HfApi(token=token).get_space_runtime(space_id).stage
    print(f"Space stage: {getattr(stage, 'value', stage)}")

    url = f"https://huggingface.co/api/spaces/{space_id}/logs/run"
    lines: list[str] = []
    started = time.monotonic()
    try:
        with requests.get(url, headers={"Authorization": f"Bearer {token}"}, stream=True, timeout=(10, 8)) as r:
            if not r.ok:
                print(f"::error::Could not read the Space logs (HTTP {r.status_code}).")
                return 1
            for raw in r.iter_lines(decode_unicode=True):
                if raw and raw.startswith("data:"):
                    try:
                        lines.append(json.loads(raw[5:]).get("data", ""))
                    except ValueError:
                        lines.append(raw[5:])
                if time.monotonic() - started > 25:
                    break
    except (requests.exceptions.ReadTimeout, requests.exceptions.ConnectionError) as exc:
        # The log stream stays open; a read timeout after the backlog is the normal end.
        # requests reports a timeout mid-stream as ConnectionError.
        if not lines:
            print(f"::error::The Space log stream sent nothing ({type(exc).__name__}).")
            return 1

    kept = [line.rstrip() for line in lines if KEEP.search(line)]
    print(f"Read {len(lines)} log lines, {len(kept)} status lines:\n")
    for line in kept[-60:]:
        print(line)
    if not kept:
        print("No status lines yet. The Space may have restarted and not logged anything since.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
