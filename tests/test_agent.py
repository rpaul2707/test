import pytest
from langgraph.checkpoint.memory import InMemorySaver

from agent import llm
from agent.graph import ask, build_graph, make_checkpointer
from agent.prompts import pick_version
from evals.run_evals import run


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)


def test_split_is_sticky_and_close_to_target():
    r = {"stable": "v1", "candidate": "v3", "candidate_percent": 10}
    picks = [pick_version(f"user-{i}", r) for i in range(5000)]
    assert picks == [pick_version(f"user-{i}", r) for i in range(5000)]
    assert 0.08 < picks.count("v3") / 5000 < 0.12


def test_zero_percent_is_a_full_rollback():
    r = {"stable": "v1", "candidate": "v3", "candidate_percent": 0}
    assert {pick_version(f"u{i}", r) for i in range(500)} == {"v1"}


def test_conversations_do_not_leak_into_each_other():
    g = build_graph(InMemorySaver())
    ask(g, "What time does the library close?", "a", "v1")
    ask(g, "When are fees due?", "b", "v1")
    msgs = g.get_state({"configurable": {"thread_id": "a"}}).values["messages"]
    assert len(msgs) == 2 and "library" in msgs[0].content


def test_state_survives_a_restart(tmp_path, monkeypatch):
    monkeypatch.setenv("STATE_DB", str(tmp_path / "s.db"))
    ask(build_graph(make_checkpointer()), "What time does the library close?", "a", "v1")
    r = ask(build_graph(make_checkpointer()), "And on weekends?", "a", "v1")
    assert "6 PM" in r["reply"]


def test_model_failure_is_handled(monkeypatch):
    def boom(*a):
        raise TimeoutError
    monkeypatch.setattr(llm, "complete", boom)
    r = ask(build_graph(InMemorySaver()), "When are fees due?", "a", "v1")
    assert r["status"] == "error" and r["error"] == "TimeoutError" and "try again" in r["reply"]


def test_gate_blocks_the_bad_prompt_and_passes_the_good_ones():
    assert [run(v, 0)["passed"] for v in ("v1", "v2", "v3")] == [True, False, True]
