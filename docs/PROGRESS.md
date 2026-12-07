# Progress

Current phase: 2 — Domain and tools (implemented, awaiting commit approval)

- [x] Review and approve scope and business rules (2026-12-07)
- [x] Approve experimental design and metrics (2026-12-07, ADR 0001)
- [x] Select model and verify costs (2026-12-07, ADR 0002; technical checks in Phase 1)
- [x] Configure environment (2026-12-07, ADR 0003; model verified, see ADR 0002)
- [x] Implement domain and tools (2026-12-07, ADR 0004)
- [ ] Implement baseline agent
- [ ] Implement reliable agent
- [ ] Run tests and benchmark
- [ ] Analyze results and document limitations
- [ ] Publish GitHub README and LinkedIn post

## Current state
Phases 0-1 committed. Phase 2 implemented locally, uncommitted: schema, ledger, PSP simulator, pure policy, three tools with harness-owned context, fixtures and reset. `uv run pytest`: 21 passed; ruff clean. CI not yet run (no remote). No agents, LLM calls or benchmark yet.

## Open items
- Developer: approve the Phase 2 commit; decide on GitHub remote (`gh` 2.4.0 is outdated).
- V1 tool-level race (check-then-act) is only measurable in the benchmark, not unit-testable deterministically.
- Verify `langchain-anthropic` / LangGraph compatibility in Phase 3.

## Next action
Plan Phase 3: V1 baseline agent (install LangChain/LangGraph incrementally, StructuredTool adapter over `tools.py`, prompt v1).

## Session log
- 2026-12-07: Phase 0 critical review; all nine recommendations approved; ADR 0001 written; plan, design and progress updated; original brief moved out of the published docs.
- 2026-12-07: Budget (US$10 cap) and model (Claude Haiku 5.5) approved; ADR 0002 written.
- 2026-12-07: Phase 1 executed. Results: `uv run pytest` 1 passed, `ruff check` clean. Model verification run: tool calling OK, temperature not settable (API 400), no dated snapshot. Recorded in ADR 0002; `verify_model.py` fixed (SDK 2.18.0 has no `temperature` argument; uses `extra_body`).
- 2026-12-07: Phase 2 executed after plan approval (D1 option A, psycopg direct, truncate+seed, harness-owned key, pydantic). ADR 0004. Results: 21 tests passed (5 repeated runs), ruff clean.
