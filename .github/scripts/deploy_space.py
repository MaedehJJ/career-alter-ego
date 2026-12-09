"""Upload the app to its Hugging Face Space and wait until it is running.

Run by .github/workflows/deploy-space.yml. Needs HF_TOKEN (write access)
and SPACE_ID (owner/name) in the environment.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parents[2]

# Only these files go to the Space.
ALLOW = [
    "app.py",
    "requirements.txt",
    "README.md",
    "assistant/*.py",
    "knowledge/*.md",
]

# Files on the Space that are not in this upload and match these are removed,
# so old code and the old CV never linger.
DELETE = [
    "*.py",
    "assistant/*",
    "knowledge/*",
    "me/*",
    "*.pdf",
    "*.txt",
]

READY = {"RUNNING"}
FAILED = {"BUILD_ERROR", "CONFIG_ERROR", "RUNTIME_ERROR", "NO_APP_FILE", "STOPPED", "PAUSED", "DELETING"}


def wait_until_running(api, space_id: str, timeout: float = 900, interval: float = 15, sleep=time.sleep) -> str:
    """Poll the Space until it is running. Returns the final stage or raises."""
    deadline = time.monotonic() + timeout
    # Give the Space a moment to pick up the new commit before trusting its stage.
    sleep(interval)
    last = None
    while True:
        stage = _stage(api, space_id)
        if stage != last:
            print(f"Space stage: {stage}", flush=True)
            last = stage
        if stage in READY:
            return stage
        if stage in FAILED:
            raise RuntimeError(f"Space ended in {stage}. Check the build and container logs on the Space page.")
        if time.monotonic() > deadline:
            raise TimeoutError(f"Space still {stage} after {int(timeout)}s.")
        sleep(interval)


def _stage(api, space_id: str) -> str:
    stage = api.get_space_runtime(space_id).stage
    return getattr(stage, "value", stage)


def main() -> int:
    token = os.environ.get("HF_TOKEN", "").strip()
    space_id = os.environ.get("SPACE_ID", "").strip()
    if not token:
        print("::error::HF_TOKEN secret is missing. Add a Hugging Face write token under Settings > Secrets and variables > Actions.")
        return 1
    if not space_id:
        print("::error::SPACE_ID is empty.")
        return 1

    api = HfApi(token=token)
    sha = os.environ.get("GITHUB_SHA", "local")[:7]
    commit = api.upload_folder(
        repo_id=space_id,
        repo_type="space",
        folder_path=str(ROOT),
        allow_patterns=ALLOW,
        delete_patterns=DELETE,
        commit_message=f"Deploy {sha} from GitHub Actions",
    )
    print(f"Uploaded: {getattr(commit, 'commit_url', commit)}", flush=True)

    try:
        wait_until_running(api, space_id)
    except (RuntimeError, TimeoutError) as exc:
        print(f"::error::{exc}")
        return 1
    print(f"Live at https://huggingface.co/spaces/{space_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
