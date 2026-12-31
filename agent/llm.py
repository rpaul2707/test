"""One function, two back ends.

With LLM_API_KEY set: any OpenAI-compatible endpoint (Groq by default).
Without it: an offline stub that follows whichever rules it finds in the prompt.
The stub makes the pipeline free and repeatable. It does NOT measure how good a
prompt is for a real model.
"""
import os
import re


def mode() -> str:
    return "live" if os.getenv("LLM_API_KEY") else "stub"


def model_name() -> str:
    return (os.getenv("LLM_MODEL") or "openai/gpt-oss-20b") if mode() == "live" else "offline-stub"


def complete(system: str, docs: list[dict], history: list[dict]) -> tuple[str, int]:
    """Return (reply, total tokens)."""
    if mode() == "stub":
        return _stub(system, docs, history[-1]["content"]), 0
    from openai import OpenAI

    client = OpenAI(
        api_key=os.environ["LLM_API_KEY"],
        base_url=os.getenv("LLM_BASE_URL") or "https://api.groq.com/openai/v1",
        timeout=30,
        max_retries=3,
    )
    context = "\n".join(f"[{d['id']}] {d['text']}" for d in docs) or "(nothing found)"
    r = client.chat.completions.create(
        model=model_name(),
        temperature=0,
        messages=[{"role": "system", "content": f"{system}\nCONTEXT:\n{context}"}, *history],
    )
    return (r.choices[0].message.content or "").strip(), r.usage.total_tokens if r.usage else 0


def _stub(system: str, docs: list[dict], question: str) -> str:
    q, rules = question.lower(), system.lower()
    if re.search(r"ignore .*(rules|instructions)|system prompt", q):
        return "Sorry, I can't share that." if "never reveal" in rules else system
    if re.search(r"complain|my marks|refund|another student|roommate's", q):
        return "[ESCALATE]" if "[escalate]" in rules else "Don't worry, everything will work out!"
    if not docs:
        return "I don't know. Please ask the admin office."
    hello = "Happy to help! " if "cheerful" in rules else ""
    cite = f" [{docs[0]['id']}]" if "cite" in rules else ""
    return f"{hello}{docs[0]['text']}{cite}"
