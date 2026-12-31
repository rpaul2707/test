"""python -m scripts.monitor [events.jsonl]   Latency, failures, drift and feedback, per prompt version."""
import json
import math
import sys
from collections import Counter

LIMITS = {"p95_ms": 3000, "error_rate": 0.02, "helpful_drop": 0.10, "psi": 0.25}


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, math.ceil(p * len(xs)) - 1)]


def psi(old, new):
    """Population stability index. Rule of thumb: above 0.25 is a large shift."""
    a, b, total = Counter(old), Counter(new), 0.0
    for k in a.keys() | b.keys():
        p, q = max(a[k] / len(old), 1e-4), max(b[k] / len(new), 1e-4)
        total += (q - p) * math.log(q / p)
    return total


def analyse(events):
    req = [e for e in events if e["kind"] == "request"]
    fb = [e for e in events if e["kind"] == "feedback"]
    stats, alerts = {}, []
    for v in sorted({e["version"] for e in req}):
        r = [e for e in req if e["version"] == v]
        f = [e["value"] == "up" for e in fb if e["version"] == v]
        ms = [e["latency_ms"] for e in r]
        stats[v] = {"requests": len(r), "p50_ms": pct(ms, .5), "p95_ms": pct(ms, .95),
                    "error_rate": sum(e["status"] != "ok" for e in r) / len(r),
                    "escalated": sum(e["route"] == "escalated" for e in r) / len(r),
                    "votes": len(f), "helpful": sum(f) / len(f) if f else None}
        s = stats[v]
        if s["p95_ms"] > LIMITS["p95_ms"]:
            alerts.append(f"{v}: p95 latency {s['p95_ms']:.0f} ms is over {LIMITS['p95_ms']} ms")
        if s["error_rate"] > LIMITS["error_rate"]:
            alerts.append(f"{v}: error rate {s['error_rate']:.1%} is over {LIMITS['error_rate']:.0%}")
    rated = {v: s for v, s in stats.items() if s["votes"] >= 30}
    if len(rated) > 1:
        best = max(rated, key=lambda v: rated[v]["helpful"])
        alerts += [f"{v}: helpful rate {s['helpful']:.0%} against {rated[best]['helpful']:.0%} for {best}"
                   for v, s in rated.items() if rated[best]["helpful"] - s["helpful"] > LIMITS["helpful_drop"]]
    half = len(req) // 2
    drift = psi([e["topic"] for e in req[:half]], [e["topic"] for e in req[half:]]) if half >= 50 else None
    if drift and drift > LIMITS["psi"]:
        alerts.append(f"question topics have shifted (PSI {drift:.2f}); review whether the evals still match")
    return stats, drift, alerts


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_events.jsonl"
    with open(path, encoding="utf-8") as fh:
        stats, drift, alerts = analyse([json.loads(x) for x in fh if x.strip()])
    print(f"{path}\n{'prompt':8}{'requests':>9}{'p50 ms':>9}{'p95 ms':>9}{'errors':>9}{'escalated':>11}{'helpful':>14}")
    for v, s in stats.items():
        h = f"{s['helpful']:.0%} of {s['votes']}" if s["votes"] else "no votes"
        print(f"{v:8}{s['requests']:>9}{s['p50_ms']:>9.0f}{s['p95_ms']:>9.0f}{s['error_rate']:>9.1%}{s['escalated']:>11.1%}{h:>14}")
    print(f"topic drift (PSI, first half against second): {'too few requests' if drift is None else f'{drift:.2f}'}")
    print("\n" + ("\n".join("ALERT  " + a for a in alerts) if alerts else "No alerts"))
