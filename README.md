---
title: Demo University help desk
sdk: gradio
sdk_version: 6.34.0
python_version: 3.12.12
app_file: app.py
---

# LLMOps help desk demo

A small LangGraph agent with everything around it that production needs: versioned prompts, an eval gate, a container, automatic deployment, staged rollouts and monitoring. The university and its rules are fictional.

## Start (no API key needed)

Needs Python 3.10 or later.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python app.py                      # http://localhost:7860
```

## The three demos

```bash
python -m scripts.demo_state                       # 1. why shared state matters
python -m evals.run_evals --versions v1 v2 v3      # 2. the gate: v2 fails on purpose
python -m scripts.monitor                          # 3. latency, failures, drift, feedback
```

`scripts.monitor` reads synthetic traffic by default. Pass `events.jsonl` to analyse your own use of the app.

## Offline stub or a real model

Without a key, an offline stub follows whichever rules it finds in the prompt. It proves that the pipeline works. It does not show how good a prompt is with a real model.

For a real model, set these variables. Any OpenAI-compatible service works; the defaults are for Groq.

| Variable | Meaning | Default |
|---|---|---|
| `LLM_API_KEY` | Your key | empty: offline stub |
| `LLM_BASE_URL` | Service address | `https://api.groq.com/openai/v1` |
| `LLM_MODEL` | Model name | `openai/gpt-oss-20b` |
| `STATE_DB` | SQLite file for conversations | empty: memory only |

Live evals wait 7 seconds between calls to respect free limits, so one version takes about 90 seconds. Free limits and model names change: check your provider's page.

## Release a prompt

1. Add `prompts/v4.yaml`. Do not edit a version that has been released.
2. In `prompts/rollout.yaml` set `candidate: v4` and `candidate_percent: 10`.
3. Open a pull request. Every live version must pass the evals.
4. Merge to deploy. Raise the percentage, or set it to 0 to roll back.
5. To promote it: `stable: v4`, `candidate: null`, `candidate_percent: 0`.

## Deploy to a Hugging Face Space (free)

A free account needs a verified email and must be more than 30 days old. It can hold up to 2 ZeroGPU Gradio Spaces. Docker Spaces need a paid plan (checked December 2026).

1. On Hugging Face create a Space with the **Gradio** SDK and **ZeroGPU** hardware.
2. Create an access token with write access to that Space.
3. In the GitHub repository, open Settings, then Secrets and variables, then Actions:
   - secret `HF_TOKEN`: the token
   - variable `HF_SPACE_ID`: `your-name/your-space`
   - optional secret `LLM_API_KEY`, for live evals
4. Push to `main`. Without `HF_SPACE_ID` the deploy job is skipped and everything else still runs.

To use a real model in the Space, also add `LLM_API_KEY` as a secret in the Space's own settings.

## Deploy to Render with Docker (free)

Create a Blueprint from this repository; `render.yaml` holds the settings. Leave `LLM_API_KEY` empty for the offline stub. The free service sleeps after 15 minutes without traffic and takes about a minute to wake.

## Container on your machine

```bash
docker build -t helpdesk .
docker run -p 7860:7860 helpdesk
```

## Files

| Path | What it is |
|---|---|
| `agent/` | The graph, prompt registry, model client and event log |
| `prompts/` | One file per prompt version, and `rollout.yaml` |
| `evals/` | Test conversations and the gate |
| `scripts/` | Demos, monitoring and deployment |
| `.github/workflows/ci-cd.yml` | The pipeline |
