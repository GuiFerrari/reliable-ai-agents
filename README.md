# Building Reliable AI Agents

Experiment comparing a baseline tool-calling AI agent (V1) with a reliability-focused agent (V2) on a synthetic refund service. Work in progress: no benchmark has been run yet. See `docs/` for the plan and experiment design.

## Setup

```bash
uv sync                      # installs Python 3.12 and dependencies
cp .env.example .env         # then fill in ANTHROPIC_API_KEY
docker compose up -d --wait  # local Postgres on port 5433
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

`uv run python scripts/verify_model.py` makes a few tiny real API calls to check model capabilities.

`uv run python scripts/run_agent.py --live --arch v1 "Refund purchase P-100"` (or `--arch v2`) runs one architecture once against the real model (a fraction of a cent) and appends the raw trial record to `results/raw/`. Tests and CI never call the model.
