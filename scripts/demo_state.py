"""Why state decides how you scale: two replicas behind a load balancer."""
import os
import tempfile

from langgraph.checkpoint.memory import InMemorySaver

from agent.graph import ask, build_graph, make_checkpointer


def conversation(title, a, b):
    print(f"\n{title}")
    for name, g, q in (("replica A", a, "What time does the library close?"), ("replica B", b, "And on weekends?")):
        ask(g, q, "student-42", "v1")
        n = len(g.get_state({"configurable": {"thread_id": "student-42"}}).values["messages"])
        print(f"  {name}: {q:36} -> messages this replica can see: {n}")


conversation("1. State in each replica's memory", build_graph(InMemorySaver()), build_graph(InMemorySaver()))
os.environ["STATE_DB"] = os.path.join(tempfile.mkdtemp(), "state.db")
conversation("2. State in a shared checkpointer", build_graph(make_checkpointer()), build_graph(make_checkpointer()))
