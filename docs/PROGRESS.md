# Progress

Current phase: 4 — Reliable agent V2 (committed, pushed, CI green)

- [x] Review and approve scope and business rules (2026-12-07)
- [x] Approve experimental design and metrics (2026-12-07, ADR 0001)
- [x] Select model and verify costs (2026-12-07, ADR 0002; technical checks in Phase 1)
- [x] Configure environment (2026-12-07, ADR 0003; model verified, see ADR 0002)
- [x] Implement domain and tools (2026-12-07, ADR 0004)
- [x] Implement baseline agent (2026-12-09, ADR 0005)
- [x] Implement reliable agent (2026-12-09, ADR 0006)
- [ ] Run tests and benchmark
- [ ] Analyze results and document limitations
- [ ] Publish GitHub README and LinkedIn post

## Current state
Phases 0-4 committed (Phase 4: `fed10e7`, pushed to `origin/main`; GitHub Actions CI passed, run 48411889849, 58 s). Phase 4 delivered: held-out case list frozen (`datasets/heldout_v1.json`), `reliable.py` (LangGraph pipeline, derived idempotency key), `audit_events` table, prompt `reliable-v1`, `TrialRecord.audit`, `scripts/verify_structured.py`, `scripts/run_agent.py --arch v1|v2` (replaces `run_v1.py`), `langgraph` declared. `uv run pytest`: 53 passed (no LLM); ruff clean. Structured output verified with claude-haiku-5-5 (both methods). Three single live V2 runs behaved as expected. Phase spend ~US$0.001. No benchmark yet.

## Open items
- Developer: check the GitHub repository visibility (public/private) before the benchmark; `gh` 2.4.0 cannot show it.
- CI warns that `actions/checkout@v4` and `astral-sh/setup-uv@v5` run on deprecated Node 20; bump when convenient.
- V1 tool-level race and V1 duplicate/injection rates are only measurable in the benchmark (Phase 5).
- Held-out case p-05 (two purchases in one message) is a declared V2 scope limitation.
- Phase 5 needs: multi-request / concurrent scenario runner, expected-effect evaluators, dev set, Wilson intervals.
- Prompts `baseline-v1` and `reliable-v1` are untuned drafts; tune on the dev set symmetrically.

## Next action
Plan Phase 5: dev set, scenario runner (sequential and concurrent requests), deterministic evaluators against `datasets/heldout_v1.json`, pilot run with spend control.

## Session log
- 2026-12-07: Phase 0 critical review; all nine recommendations approved; ADR 0001 written; plan, design and progress updated; original brief moved out of the published docs.
- 2026-12-07: Budget (US$10 cap) and model (Claude Haiku 5.5) approved; ADR 0002 written.
- 2026-12-07: Phase 1 executed. Results: `uv run pytest` 1 passed, `ruff check` clean. Model verification run: tool calling OK, temperature not settable (API 400), no dated snapshot. Recorded in ADR 0002; `verify_model.py` fixed (SDK 2.18.0 has no `temperature` argument; uses `extra_body`).
- 2026-12-07: Phase 2 executed after plan approval (D1 option A, psycopg direct, truncate+seed, harness-owned key, pydantic). ADR 0004. Results: 21 tests passed (5 repeated runs), ruff clean.
- 2026-12-09: Phase 3 executed after plan approval. Compatibility spike OK (no sampling params sent, tool calling, usage metadata). 30 tests passed, ruff clean, 3 live single-trial runs (~US$0.003). ADR 0005.
- 2026-12-09: Phase 4 executed after plan approval (all five recommended options). Held-out list frozen first; structured-output spike OK; V2 implemented. ADR 0006. 53 tests passed, ruff clean, 3 live single runs (~US$0.001).
- 2026-12-09: Phase 4 committed (`fed10e7`) and pushed to the existing remote; CI green.
