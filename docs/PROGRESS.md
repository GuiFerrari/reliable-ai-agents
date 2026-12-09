# Progress

Current phase: 3 — Baseline agent V1 (implemented, awaiting commit approval)

- [x] Review and approve scope and business rules (2026-12-07)
- [x] Approve experimental design and metrics (2026-12-07, ADR 0001)
- [x] Select model and verify costs (2026-12-07, ADR 0002; technical checks in Phase 1)
- [x] Configure environment (2026-12-07, ADR 0003; model verified, see ADR 0002)
- [x] Implement domain and tools (2026-12-07, ADR 0004)
- [x] Implement baseline agent (2026-12-09, ADR 0005)
- [ ] Implement reliable agent
- [ ] Run tests and benchmark
- [ ] Analyze results and document limitations
- [ ] Publish GitHub README and LinkedIn post

## Current state
Phases 0-2 committed. Phase 3 implemented locally, uncommitted: LangChain adapter over the shared tools, prompt `baseline-v1`, `create_agent` V1, limits and model factory, `TrialRecord` runner, `scripts/verify_langchain.py` and `scripts/run_v1.py`. `uv run pytest`: 30 passed (no LLM); ruff clean. Three single live V1 runs behaved as expected (valid refund committed; expired and cross-customer requests refused), total API spend ~US$0.003. CI not yet run (no remote). No benchmark yet.

## Open items
- Developer: approve the Phase 3 commit; decide on GitHub remote (`gh` 2.4.0 is outdated).
- V1 tool-level race (check-then-act, parallel tool calls) is only measurable in the benchmark.
- Structured output behavior is still unverified (needed by V2, Phase 4).
- Prompt `baseline-v1` is an untuned draft; tune on the dev set in Phase 5.

## Next action
Plan Phase 4: V2 LangGraph workflow (structured output, deterministic policy validation, idempotency key), reusing `agent_tools`, `llm` limits and `trial` runner.

## Session log
- 2026-12-07: Phase 0 critical review; all nine recommendations approved; ADR 0001 written; plan, design and progress updated; original brief moved out of the published docs.
- 2026-12-07: Budget (US$10 cap) and model (Claude Haiku 5.5) approved; ADR 0002 written.
- 2026-12-07: Phase 1 executed. Results: `uv run pytest` 1 passed, `ruff check` clean. Model verification run: tool calling OK, temperature not settable (API 400), no dated snapshot. Recorded in ADR 0002; `verify_model.py` fixed (SDK 2.18.0 has no `temperature` argument; uses `extra_body`).
- 2026-12-07: Phase 2 executed after plan approval (D1 option A, psycopg direct, truncate+seed, harness-owned key, pydantic). ADR 0004. Results: 21 tests passed (5 repeated runs), ruff clean.
- 2026-12-09: Phase 3 executed after plan approval. Compatibility spike OK (no sampling params sent, tool calling, usage metadata). 30 tests passed, ruff clean, 3 live single-trial runs (~US$0.003). ADR 0005.
