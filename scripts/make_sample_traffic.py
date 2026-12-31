"""Writes data/sample_events.jsonl: SYNTHETIC traffic for the monitoring demo.
Story: v3 passed its evals, but it is slower and students like it less. Questions also shift
from the library towards fees as the deadline approaches."""
import json
import random
from pathlib import Path

random.seed(7)
events, t0 = [], 1_798_770_600
TOPICS = ["fees", "library", "exam", "hostel", "id", "none"]
for i in range(1200):
    late, v3 = i >= 600, random.random() < 0.25
    topic = random.choices(TOPICS, [45, 12, 15, 8, 6, 14] if late else [15, 35, 20, 12, 10, 8])[0]
    bad = random.random() < 0.012
    ms = 30000 if bad else random.lognormvariate(7.35 if v3 else 6.9, 0.35)
    base = {"ts": t0 + i * 60, "thread": f"synthetic{i}", "version": "v3" if v3 else "v1"}
    events.append(base | {"kind": "request", "status": "error" if bad else "ok", "topic": topic,
                          "route": "error" if bad else random.choices(["answered", "escalated"], [90, 10])[0],
                          "latency_ms": round(ms, 1), "tokens": random.randint(280, 460)})
    if random.random() < 0.35 and not bad:
        events.append(base | {"kind": "feedback", "value": "up" if random.random() < (0.66 if v3 else 0.84) else "down"})
out = Path(__file__).resolve().parent.parent / "data" / "sample_events.jsonl"
out.write_text("\n".join(map(json.dumps, events)) + "\n", encoding="utf-8")
print(f"{len(events)} synthetic events -> {out.name}")
