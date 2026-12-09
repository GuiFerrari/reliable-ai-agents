# ADR 0005: V1 baseline agent (Phase 3)

Status: Accepted (2026-12-09). Completes the Phase 1 checklist item "langchain-anthropic / LangGraph compatibility" (ADR 0002).

## Context
V1 must be a realistic LLM + policy prompt + tool-calling agent, measured by the same recorder and run under the same limits as the future V2 (ADR 0001, item 8: same agent library).

## Decision
1. **`langchain.agents.create_agent`** (LangChain 1.5.3, built on LangGraph 1.3.0) with `langchain-anthropic` 1.9.0. Dependencies added: `langchain`, `langchain-anthropic` (LangGraph, LangSmith, langchain-core arrive transitively; LangSmith tracing stays off).
2. **Shared adapter** `agent_tools.py`: `StructuredTool`s over `tools.py`, closing over the harness `ToolContext`. Schemas expose only business arguments. Unexpected tool exceptions become an `internal_error` result.
3. **Prompt `baseline-v1`** is a Python constant (`prompts.py`) with a sha256 prefix recorded per trial; today's date comes from the injectable clock. It states the full policy in prose, including "never refund twice". It is a first draft: tuning happens on the dev set in Phase 5, symmetrically with V2.
4. **Limits shared by V1 and V2** (`llm.py`): `recursion_limit` 21 (~10 model calls), `max_tokens` 1024, provider request timeout 60 s, provider retries 2, no sampling parameters. Hitting the step limit is a trial outcome (`limit_exceeded`), not an exception.
5. **`TrialRecord`** (`trial.py`, JSONL under `results/raw/`, git-ignored): config, prompt version and hash, commit SHA and dirty flag, library versions, duration, model calls, max parallel tool calls, input/output tokens, estimated cost (dated price constants), tool calls with result status, final message, and the ledger after the run. The runner works with any graph with message state, so V2 reuses it. It only records; evaluators are Phase 5.
6. **Spend control**: real calls only through scripts that require `--live` and enforce `--max-cost`; the test suite and CI never call the LLM (scripted fake model in `tests/fakes.py`). Provider console limit remains the backstop.

## Alternatives
Manual loop with the `anthropic` SDK (different library from V2, reimplements limits and telemetry; kept as fallback, not needed); raw LangGraph for V1 (anticipates Phase 4); prompt as `.md` package data (needs packaging for no gain); `Agent` Protocol (one implementation); live tests behind a pytest marker (scripts with `--live` are enough for now).

## Consequences
- **Wall-clock timeout is per provider request (60 s), not per trial.** A trial is bounded by `recursion_limit` x request timeout in the worst case; no hard per-trial wall clock.
- **When `invoke` raises, partial messages are lost**, so tokens and tool calls of that trial are recorded as 0/empty with `outcome=error`. Failed trials must be reported, not dropped. If this matters in Phase 5, switch to streaming state.
- `output_tokens` as reported by langchain-anthropic includes reasoning tokens (observed `reasoning` detail in the spike); cost uses them as output.
- The model may emit parallel tool calls; LangGraph runs them concurrently. Not disabled (would favor V1); recorded as `max_parallel_tool_calls`.
- Tool `internal_error` handling is basic by design (baseline).

## Evidence
- Spike (`scripts/verify_langchain.py`): payload keys `max_tokens, messages, model` (no sampling params); `create_agent` loop with tool call works; reported model `claude-haiku-5-5`; `usage_metadata` populated.
- Live V1 runs (1 trial each, not benchmark data): valid refund P-100 -> 1 ledger entry, 3 model calls, 2903 in / 253 out tokens, ~3.5 s, ~US$0.0004; P-102 (31 days) -> refused, 0 entries; P-200 (other customer) -> `not_found`, 0 entries. Total live spend in the phase ~US$0.003.
- `uv run pytest`: 30 passed (21 previous + 9 new, no LLM). `ruff check` and `ruff format` clean.
