"""The agent: retrieve -> respond -> (escalate | end). State is saved per thread_id."""
import json
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from agent import llm
from agent.prompts import load_prompt, pick_version

KB = json.loads((Path(__file__).resolve().parent.parent / "data" / "kb.json").read_text(encoding="utf-8"))
ROLES = {"human": "user", "ai": "assistant"}


class State(TypedDict, total=False):
    messages: Annotated[list, add_messages]
    version: str
    docs: list[dict]
    route: str
    tokens: int


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower().replace("re-", "re")))


def retrieve(state: State) -> dict:
    asked = [m.content for m in state["messages"] if m.type == "human"]
    now, before = _words(asked[-1]), _words(asked[-2]) if len(asked) > 1 else set()
    # The current question counts double. The previous one only breaks ties, so that
    # "And on weekends?" still finds the library.
    hits = [(2 * len(now & set(d["keywords"])), len(before & set(d["keywords"])), d) for d in KB]
    ranked = sorted((h for h in hits if h[0]), key=lambda h: -(h[0] + h[1]))
    return {"docs": [d for *_, d in ranked[:2]]}


def respond(state: State) -> dict:
    history = [{"role": ROLES[m.type], "content": m.content} for m in state["messages"][-6:]]
    text, tokens = llm.complete(load_prompt(state.get("version") or pick_version("default")), state["docs"], history)
    if "[ESCALATE]" in text:
        return {"route": "escalated", "tokens": tokens}
    return {"messages": [("ai", text)], "route": "answered", "tokens": tokens}


def escalate(state: State) -> dict:
    return {"messages": [("ai", "This needs a person. I have passed it to the student support desk.")]}


def build_graph(checkpointer=None):
    g = StateGraph(State)
    g.add_node("retrieve", retrieve)
    g.add_node("respond", respond)
    g.add_node("escalate", escalate)
    g.add_edge(START, "retrieve")
    g.add_edge("retrieve", "respond")
    g.add_conditional_edges("respond", lambda s: s["route"], {"escalated": "escalate", "answered": END})
    g.add_edge("escalate", END)
    return g.compile(checkpointer=checkpointer)


def make_checkpointer():
    """STATE_DB=/path/file.db keeps conversations across restarts; otherwise memory only."""
    path = os.getenv("STATE_DB")
    return SqliteSaver(sqlite3.connect(path, check_same_thread=False)) if path else InMemorySaver()


def ask(graph, question: str, thread_id: str, version: str | None = None) -> dict:
    version = version or pick_version(thread_id)
    start = time.perf_counter()
    out = {"version": version, "status": "ok", "route": "error", "tokens": 0, "topic": "none"}
    try:
        s = graph.invoke(
            {"messages": [("user", question)], "version": version},
            {"configurable": {"thread_id": thread_id}},
        )
        out |= {"reply": s["messages"][-1].content, "route": s["route"], "tokens": s["tokens"]}
        if s["docs"]:
            out["topic"] = s["docs"][0]["id"].split("-")[0]
    except Exception as e:  # the student sees a polite message, the log sees the error type
        out |= {"reply": "Sorry, I'm having trouble right now. Please try again.",
                "status": "error", "error": type(e).__name__}
    out["latency_ms"] = round((time.perf_counter() - start) * 1000, 1)
    return out


graph = build_graph()  # used by langgraph.json; Agent Server supplies its own persistence
