"""Gradio app. The same file runs on a laptop, in Docker, on Render and on a Hugging Face Space."""
import os
import uuid

import gradio as gr

from agent import llm, telemetry
from agent.graph import ask, build_graph, make_checkpointer

try:  # Free Hugging Face Spaces run on ZeroGPU, which looks for a decorated function.
    import spaces

    @spaces.GPU
    def _zerogpu_marker():
        return None
except ImportError:
    pass

GRAPH = build_graph(make_checkpointer())


def chat(question, history, thread_id):
    if not question.strip():
        return "", history, thread_id, ""
    thread_id = thread_id or uuid.uuid4().hex
    r = ask(GRAPH, question, thread_id)
    telemetry.log("request", thread_id, **{k: v for k, v in r.items() if k != "reply"})
    history = history + [{"role": "user", "content": question}, {"role": "assistant", "content": r["reply"]}]
    info = f"prompt **{r['version']}** · route **{r['route']}** · {r['latency_ms']} ms · model `{llm.model_name()}`"
    return "", history, thread_id, info


def vote(value, thread_id):
    if thread_id:
        from agent.prompts import pick_version
        telemetry.log("feedback", thread_id, version=pick_version(thread_id), value=value)
        gr.Info("Thanks for the feedback")


with gr.Blocks(title="Demo University help desk") as demo:
    gr.Markdown("# Demo University help desk\nA teaching demo. The university and its rules are fictional.")
    thread = gr.State("")
    box = gr.Chatbot(height=380, label="Conversation")
    msg = gr.Textbox(label="Ask a question", placeholder="When are fees due?")
    info = gr.Markdown()
    with gr.Row():
        up, down = gr.Button("Helpful"), gr.Button("Not helpful")
        new = gr.Button("New conversation")
    msg.submit(chat, [msg, box, thread], [msg, box, thread, info])
    up.click(lambda t: vote("up", t), thread, None)
    down.click(lambda t: vote("down", t), thread, None)
    new.click(lambda: ([], "", ""), None, [box, thread, info])

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=int(os.getenv("PORT", "7860")))
