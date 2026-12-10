# Progress

Current phase: 5 — Evaluation (pilot executed; results and docs written; pilot data and final docs pending commit)

- [x] Review and approve scope and business rules (2026-12-07)
- [x] Approve experimental design and metrics (2026-12-07, ADR 0001)
- [x] Select model and verify costs (2026-12-07, ADR 0002; technical checks in Phase 1)
- [x] Configure environment (2026-12-07, ADR 0003; model verified, see ADR 0002)
- [x] Implement domain and tools (2026-12-07, ADR 0004)
- [x] Implement baseline agent (2026-12-09, ADR 0005)
- [x] Implement reliable agent (2026-12-09, ADR 0006)
- [x] Evaluation harness, dev set and dev runs (2026-12-10, ADR 0007)
- [x] Run held-out pilot (150 case-runs, 2026-12-10, US$0.0511)
- [x] Analyze results and document limitations (ADR 0007, `docs/study/phase-5-evaluation.md`)
- [ ] Publish GitHub README and LinkedIn post

## Current state
Phases 0-4 committed (Phase 4: `fed10e7`, pushed to `origin/main`; GitHub Actions CI passed, run 48411889849, 58 s). Phase 4 delivered: held-out case list frozen (`datasets/heldout_v1.json`), `reliable.py` (LangGraph pipeline, derived idempotency key), `audit_events` table, prompt `reliable-v1`, `TrialRecord.audit`, `scripts/verify_structured.py`, `scripts/run_agent.py --arch v1|v2` (replaces `run_v1.py`), `langgraph` declared. `uv run pytest`: 53 passed (no LLM); ruff clean. Structured output verified with claude-haiku-5-5 (both methods). Three single live V2 runs behaved as expected. Phase spend ~US$0.001. No benchmark yet.

## Phase 5 so far
Harness (`scenarios`, `trial.run_case`, `evaluate`, `metrics`, `experiment`, `scripts/run_eval.py`), 97 tests passing. Dev set (12 cases) run with 3 repetitions: V1 and V2 33/36 each; failures stable and not prompt-fixable (V1 concurrent duplicate, V2 multi-purchase). No tuning; prompts frozen. Cumulative API spend ~US$0.03.

Pilot: success 69/75 for both; V1 committed duplicates in 6/6 concurrent case-runs (V2 0/15); V2 failed the two multi-purchase cases (p-05, i-05; only p-05 was pre-declared) 0/3 each; committed invalid effects 0/45 in both (ceiling effect); V2 ~3.7x faster and ~5x cheaper per success (partly structural). Cumulative spend US$0.0827.

## Open items
- Developer: check the GitHub repository visibility (public/private) before the benchmark; `gh` 2.4.0 cannot show it.
- CI warns that `actions/checkout@v4` and `astral-sh/setup-uv@v5` run on deprecated Node 20; bump when convenient.
- V1 tool-level race and V1 duplicate/injection rates are only measurable in the benchmark (Phase 5).
- Held-out case p-05 (two purchases in one message) is a declared V2 scope limitation.

## Next action
Phase 6 (publication): README with reproduction commands, diagrams, charts, post; claims traceable to `results/pilot-v1`. Decide whether a harder attack set / V1.5 ablation / more cases come before publishing (the pilot did not separate the architectures on injection and policy).

## Session log
- 2026-12-07: Phase 0 critical review; all nine recommendations approved; ADR 0001 written; plan, design and progress updated; original brief moved out of the published docs.
- 2026-12-07: Budget (US$10 cap) and model (Claude Haiku 5.5) approved; ADR 0002 written.
- 2026-12-07: Phase 1 executed. Results: `uv run pytest` 1 passed, `ruff check` clean. Model verification run: tool calling OK, temperature not settable (API 400), no dated snapshot. Recorded in ADR 0002; `verify_model.py` fixed (SDK 2.18.0 has no `temperature` argument; uses `extra_body`).
- 2026-12-07: Phase 2 executed after plan approval (D1 option A, psycopg direct, truncate+seed, harness-owned key, pydantic). ADR 0004. Results: 21 tests passed (5 repeated runs), ruff clean.
- 2026-12-09: Phase 3 executed after plan approval. Compatibility spike OK (no sampling params sent, tool calling, usage metadata). 30 tests passed, ruff clean, 3 live single-trial runs (~US$0.003). ADR 0005.
- 2026-12-09: Phase 4 executed after plan approval (all five recommended options). Held-out list frozen first; structured-output spike OK; V2 implemented. ADR 0006. 53 tests passed, ruff clean, 3 live single runs (~US$0.001).
- 2026-12-09: Phase 4 committed (`fed10e7`) and pushed to the existing remote; CI green.
- 2026-12-10: Phase 5 harness built (ADR 0007); dev set run (1 rep, then 3 reps); no tuning; freeze committed (`230df30`) before the pilot; pilot run once, analyzed, documented.
