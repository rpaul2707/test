"""Uploads this folder to an existing Hugging Face Space and waits until it runs.
Needs HF_TOKEN (write access) and HF_SPACE_ID (user/space)."""
import os
import sys
import time

from huggingface_hub import HfApi

BAD = {"BUILD_ERROR", "RUNTIME_ERROR", "CONFIG_ERROR", "NO_APP_FILE"}


def main(api=None, wait=10, tries=60) -> int:
    space, api = os.environ["HF_SPACE_ID"], api or HfApi(token=os.environ["HF_TOKEN"])
    sha = os.getenv("GITHUB_SHA", "local")[:7]
    api.upload_folder(repo_id=space, repo_type="space", folder_path=".", commit_message=f"Deploy {sha}",
                      ignore_patterns=[".git/*", ".github/*", ".venv/*", "**/__pycache__/*", ".pytest_cache/*",
                                       "events.jsonl", "*.db", ".env"])
    time.sleep(wait)  # give the Space time to leave its old RUNNING state
    for _ in range(tries):
        stage = str(getattr(api.get_space_runtime(space), "stage", ""))
        print("Space stage:", stage, flush=True)
        if stage == "RUNNING":
            return 0
        if stage in BAD:
            return 1
        time.sleep(wait)
    print("Timed out waiting for the Space")
    return 1


if __name__ == "__main__":
    sys.exit(main())
