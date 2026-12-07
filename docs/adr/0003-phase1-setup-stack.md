# ADR 0003: Phase 1 setup stack

Status: Accepted (2026-12-07)

## Context
Phase 1 needs a reproducible environment without speculative dependencies.

## Decision
- Python 3.12 pinned via `.python-version`; `uv` manages the interpreter, dependencies and `uv.lock`; `src/` layout.
- Runtime deps: `anthropic` (model verification now; the SDK stays useful for isolating model behavior), `psycopg[binary]` (v3 driver, smoke test; SQLAlchemy arrives in Phase 2). Dev deps: `pytest`, `ruff`.
- LangChain and LangGraph are NOT installed yet; they enter in Phases 3-4 when used.
- Postgres 17 (alpine) via Docker Compose on host port 5433 to avoid clashing with a local Postgres; same image as the CI service container. Credentials are local-only and synthetic.
- CI (GitHub Actions): `ruff check`, `ruff format --check`, `pytest` with a Postgres service. No LLM calls in CI.
- Minimal directory layout (`src/`, `tests/`, `scripts/`); the full tree from the original brief is not created in advance.
- Package authors metadata removed from `pyproject.toml` to avoid committing a personal email.

## Alternatives
Local Postgres install (version drift); installing LangChain now (unused dependency); full directory tree (empty speculative folders).

## Consequences
The CI workflow has not run on GitHub yet (no remote). Model capability verification is pending the developer's API key.

## Evidence
Local: `uv run pytest` 1 passed (Postgres smoke test); `ruff check` clean.
