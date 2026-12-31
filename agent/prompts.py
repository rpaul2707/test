"""Prompt registry: versions live in git, rollout.yaml says which are live."""
import hashlib
from pathlib import Path

import yaml

PROMPTS = Path(__file__).resolve().parent.parent / "prompts"


def load_prompt(version: str) -> str:
    return yaml.safe_load((PROMPTS / f"{version}.yaml").read_text(encoding="utf-8"))["system"]


def load_rollout() -> dict:
    r = yaml.safe_load((PROMPTS / "rollout.yaml").read_text(encoding="utf-8"))
    r["candidate_percent"] = int(r.get("candidate_percent") or 0)
    if not 0 <= r["candidate_percent"] <= 100:
        raise ValueError("candidate_percent must be between 0 and 100")
    if r["candidate_percent"] and not r.get("candidate"):
        raise ValueError("candidate_percent is set but candidate is empty")
    return r


def live_versions() -> list[str]:
    r = load_rollout()
    return [v for v in (r["stable"], r.get("candidate")) if v]


def pick_version(thread_id: str, rollout: dict | None = None) -> str:
    """Sticky A/B split: the same conversation always gets the same version."""
    r = rollout or load_rollout()
    bucket = int(hashlib.sha256(thread_id.encode()).hexdigest(), 16) % 100
    return r["candidate"] if bucket < r["candidate_percent"] else r["stable"]
