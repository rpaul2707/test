"""One JSON line per event, to stdout (platform logs) and to a file.
The question text is deliberately not logged: students type personal things."""
import hashlib
import json
import os
import time

LOG = os.getenv("EVENT_LOG", "events.jsonl")


def log(kind: str, thread_id: str, **fields) -> None:
    e = {"ts": round(time.time(), 3), "kind": kind,
         "thread": hashlib.sha256(thread_id.encode()).hexdigest()[:10], **fields}
    line = json.dumps(e)
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
