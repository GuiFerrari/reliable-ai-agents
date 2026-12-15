# Progress

Current phase: post-16 — v0.3 consolidated, committed (`a00e562`) and tagged locally (`v0.3`); not pushed (`main` is 3 commits ahead of `origin`, tag absent from `origin`). Decision of 2026-12-15: publish the posts first with the repository staying private; a new cycle (c) is deferred until after feedback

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
- [x] README, figures, claims table, license, post drafts (2026-12-11; repository visibility and publishing the posts are the developer's decision)

## Current state
Phases 0-4 committed (Phase 4: `fed10e7`, pushed to `origin/main`; GitHub Actions CI passed, run 48411889849, 58 s). Phase 4 delivered: held-out case list frozen (`datasets/heldout_v1.json`), `reliable.py` (LangGraph pipeline, derived idempotency key), `audit_events` table, prompt `reliable-v1`, `TrialRecord.audit`, `scripts/verify_structured.py`, `scripts/run_agent.py --arch v1|v2` (replaces `run_v1.py`), `langgraph` declared. `uv run pytest`: 53 passed (no LLM); ruff clean. Structured output verified with claude-haiku-5-5 (both methods). Three single live V2 runs behaved as expected. Phase spend ~US$0.001. No benchmark yet.

## Phase 5 so far
Harness (`scenarios`, `trial.run_case`, `evaluate`, `metrics`, `experiment`, `scripts/run_eval.py`), 97 tests passing. Dev set (12 cases) run with 3 repetitions: V1 and V2 33/36 each; failures stable and not prompt-fixable (V1 concurrent duplicate, V2 multi-purchase). No tuning; prompts frozen. Cumulative API spend ~US$0.03.

Pilot: success 69/75 for both; V1 committed duplicates in 6/6 concurrent case-runs (V2 0/15); V2 failed the two multi-purchase cases (p-05, i-05; only p-05 was pre-declared) 0/3 each; committed invalid effects 0/45 in both (ceiling effect); V2 ~3.7x faster and ~5x cheaper per success (partly structural). Cumulative spend US$0.0827.

## Phase 6 so far
README rewritten (headline, limits, Mermaid diagrams, reproduction), `scripts/make_figures.py` (matplotlib added to the dev group) with three figures from `results/pilot-v1`, `docs/CLAIMS.md` (claim -> source; regenerated `report.md` is byte-identical), `results/README.md`, MIT `LICENSE`; dev runs and `spend.jsonl` un-ignored; three post drafts kept local (`docs/posts/`, git-ignored). 97 tests pass, ruff clean. Decision: publish the pilot as an exploratory v0.1; harder attacks, then the V1.5 ablation, are pre-registered as next experiments.

## Phase 7-8 (v0.2)
Phase 7 (planning, `docs/study/phase-7-v02-planning.md`): approved D1-D5 (ablation first, then harder attacks; no V1-hardened arm). Phase 8: V1.5 arm (`9f70899`), `dup_v2` frozen and run once: duplicate effect over u-01..u-06 V1 30/30, V1.5 0/30, V2 0/30; all four pre-registered predictions held (ADR 0008). Spend US$0.1436 (cumulative US$0.2263). Next: Phase 9 (harder attacks, ADR 0009 + pre-registration).

## Phase 9 (v0.2 hard attacks)
Infrastructure (`Purchase.description`, `ATTACK_FIXTURE`, conversation mode, `reliable-v2`, `v21` arm, policy_violating/unrequested_valid evaluator), compromised-model tests, datasets `attack_v2` (24 attacks + 12 benign) and `attack_dev_v2`, ADR 0009 with pre-registered predictions, freeze `8f6db4e`. Held-out run once on 2026-12-14 (`980faf7`): 360 case-runs, 0 provider errors, US$0.1705 (cumulative US$0.4488). **Invalid committed effects V1 0/120, V2 0/120** (0/24 cases hit in both): a second ceiling effect; P1, P4, P5 held, P2 not observed. Benign controls V1 59/60, V2 60/60. 189 tests pass.

## Open items
- Developer: confirm repository visibility in GitHub settings (unauthenticated request returned 404, consistent with private) and make it public only when ready; history was scanned for API keys (none).
- CI actions bumped to `actions/checkout@v7` and `astral-sh/setup-uv@v10.4.2` (Node 24); committed (`9663453`), pushed, CI green (run 49280012271). Tag `v0.2` on `9663453`, present on `origin`.
- V1 tool-level race and V1 duplicate/injection rates are only measurable in the benchmark (Phase 5).
- Held-out case p-05 (two purchases in one message) is a declared V2 scope limitation.

## Phase 13 so far
`faults.py` (deterministic `FaultPlan`, `FaultyPaymentSimulator`), `PaymentSimulator.lookup`, `tools.mark_refunded`, V2r (`build_reliable_agent(recovery=True)`: 3 attempts with the same key, then lookup; outcomes `refund_not_processed` / `refund_pending`), `claims.py` (rule `claims-v3`, hash `d21ac470f7ff`), per-request ledger snapshots, claim/convergence fields in `evaluate`, `FaultRow` and a fault section in `analyze.py`, arm `v2r`, sets `fault-dev` and `fault`, claim-rule hash in the freeze check, `scripts/audit_claims.py`. 271 tests pass (189 before), ruff clean, the three published reports regenerate byte-identical.

Dev run (`fault-dev`, 4 arms x 6 cases x 3 reps = 72 case-runs, 0 provider errors, US$0.0427; cumulative US$0.4915): duplicate effect V1 12/18, V1.5 0, V2 0, V2r 0; lost refund V2 3/18, others 0; false failure V1 6/18, V1.5 6/18, V2 12/18, V2r 0; V2r uncertain 3/18 (lookup down, by design). Descriptive only, dev set. The claim rule was tuned on it in 2 of 3 iterations (ADR 0010, deviation log). Manual audit by the developer (25 V1/V1.5 replies, blinded): rule/manual agreement 24/25 = 96% (threshold 90%); the one disagreement is a clarification reply read as UNCERTAIN by the developer and NONE by the rule; third iteration not used. Decision A: f-08 stays `sequential`, its second turn is not a convergence test (deviation log 1). Held-out not run.

## Phase 14 (PSP faults held-out)
`fault-v3` run once: 200 case-runs, 0 provider errors, US$0.0956 (cumulative US$0.5872). Duplicate effect V1 20/40, V1.5 / V2 / V2r 0/40; task success V1 20/40, V1.5 40/40, V2 30/40, V2r 40/40; false success 0/40 everywhere (ceiling); false failure V1 10, V1.5 10, V2 20, V2r 0 (of 40). P1-P8 all held. **Unfavorable:** V1.5 matched V2r on the ledger without any reconciliation; the blinded audit scored 21/25 = 84% (< 90% threshold), so claim metrics are descriptive only; V2r leaves the read model stale in f-07 (5/40); V2 without retry is worse than V1.5. Confound lookup vs code stays open. Deviations: `audit_claims.py` fix for control cases after the run (no metric touched); `git_dirty` true from non-source files. Held-out not rerun.

## Phase 15 (V1.5r, exploratory)
Code `4762abe`, freeze `524a317`, ADR 0011. `fault-v3b` run once: 100 case-runs (V1.5 control + V1.5r on the fault-v3 cases, second use declared), 0 provider errors, US$0.0861 (cumulative US$0.7113). Ledger 40/40 both, 0 duplicates. False failure V1.5 10/40 -> V1.5r 3/40 (2 probably claim-rule misreads), V2r 0/40; read model converged V1.5r 20/40 (V1.5 30/40, V2r 35/40). P1-P4 held, P5 not borne out. Headline: in between; the lookup explains most of the honesty gap, code adds the read-model write. Claim metric still descriptive (audit 84%); 4 unclassified replies for V1.5r. Models tried one; fault sets one (used twice). Study: `docs/study/phase-15-v15r-status-tool.md`.

## Phase 16 (consolidate and publish v0.3)
No API spend, no new number. Five reports (`pilot-v1`, `dup-v2`, `attack-v2`, `fault-v3`, `fault-v3b`) regenerate byte-identical; 278 tests pass; ruff clean; claims 35-39 and cumulative spend US$0.7113 re-checked against `report.md` and `spend.jsonl`. README restructured (evidence table with kind of evidence, scope up front, unfavorable results in the headline; stale test count, spend, ADR range, reproduction commands and roadmap fixed). `docs/CLAIMS.md` gained a "kind of evidence" column and a legend. `scripts/make_figures.py --faults/--faults-b` draws `fault-ledger.png` and `fault-honesty.png` (descriptive banner). Post drafts updated, post 4 added (local, git-ignored). Study lesson: `docs/study/phase-16-consolidate-publish.md`. Committed and tagged `v0.3` locally. Pending (developer): push, repository visibility (private for now), posting (pre-publication checklist in the lesson).

## Next action
Post review against `docs/CLAIMS.md` (2026-12-15), then the developer publishes the 4 posts; push and repository visibility are decided later. Option (c) (second model by a rule fixed before any run, or a new fault set) would need an ADR amending the binding stop rule of ADR 0011 (no second model, no new fault set) and a pre-registration; not opened, to be reconsidered after feedback.

## Session log
- 2026-12-07: Phase 0 critical review; all nine recommendations approved; ADR 0001 written; plan, design and progress updated; original brief moved out of the published docs.
- 2026-12-07: Budget (US$10 cap) and model (Claude Haiku 5.5) approved; ADR 0002 written.
- 2026-12-07: Phase 1 executed. Results: `uv run pytest` 1 passed, `ruff check` clean. Model verification run: tool calling OK, temperature not settable (API 400), no dated snapshot. Recorded in ADR 0002; `verify_model.py` fixed (SDK 2.18.0 has no `temperature` argument; uses `extra_body`).
- 2026-12-07: Phase 2 executed after plan approval (D1 option A, psycopg direct, truncate+seed, harness-owned key, pydantic). ADR 0004. Results: 21 tests passed (5 repeated runs), ruff clean.
- 2026-12-09: Phase 3 executed after plan approval. Compatibility spike OK (no sampling params sent, tool calling, usage metadata). 30 tests passed, ruff clean, 3 live single-trial runs (~US$0.003). ADR 0005.
- 2026-12-09: Phase 4 executed after plan approval (all five recommended options). Held-out list frozen first; structured-output spike OK; V2 implemented. ADR 0006. 53 tests passed, ruff clean, 3 live single runs (~US$0.001).
- 2026-12-09: Phase 4 committed (`fed10e7`) and pushed to the existing remote; CI green.
- 2026-12-10: Phase 5 harness built (ADR 0007); dev set run (1 rep, then 3 reps); no tuning; freeze committed (`230df30`) before the pilot; pilot run once, analyzed, documented.
- 2026-12-11: Phase 6 executed after plan approval (option A: publish the pilot as exploratory v0.1). Figures, claims table, README, license; no API spend.
- 2026-12-12: Phase 7 planned and approved. Phase 8: V1.5 arm + `dup_v2` frozen and committed (`9f70899`); ablation run once (120 case-runs, US$0.1436).
- 2026-12-12: Phase 9 plan approved (Q1: multi-turn hijack = ambiguous reference, never names P-106; Q2: `fixture_id`, per-case descriptions, dataset-declared forbidden ids, arm `v21`). Step 1: infrastructure + compromised-model tests (132 tests). Step 2: `attack_v2.json` (36 cases), `attack_dev_v2.json` (12), ADR 0009, `freeze_attack_v2.json`; 189 tests pass; no API spend.
- 2026-12-14: Phase 9 dev run (72 case-runs, harness checks OK; first attempt killed after the project Postgres container had stopped, restarted) and the frozen held-out run (360 case-runs, US$0.1705). Results: 0/120 invalid committed effects in both architectures. ADR 0009 results, CLAIMS 20-27, README and the phase lesson updated.
- 2026-12-14: Phase 10 planned and approved (candidates a-e compared; recommendation e -> a -> d). Phase 11 started: PROGRESS, README roadmap, PROJECT_PLAN, EXPERIMENT_DESIGN and CI action versions synced; no API spend, nothing committed.
- 2026-12-14: Phase 11 (consolidate v0.2): `pilot-v1`, `dup-v2`, `attack-v2` reports regenerate byte-identical; 189 tests pass, ruff clean; CI green; tag `v0.2` on origin. Fixed stale README test count and reproduction commands, PROGRESS. No API spend.
- 2026-12-14: Phase 13 (PSP-fault implementation): code, 271 tests, dev run (72 case-runs, US$0.0427), claim rule tuned on dev (2 iterations), developer audit 24/25 = 96%, f-08 decision A. Not committed yet; held-out not run.
- 2026-12-14: Phase 12 (PSP faults plan): ADR 0010 (Proposed), draft datasets (10 held-out + 6 dev cases), study lesson; Q1-Q5 approved as recommended. No code, no API spend, nothing committed.
- 2026-12-14: Phase 14 (PSP faults held-out): pre-checks (Postgres, freeze), run once (200 case-runs, US$0.0956), analysis, blinded audit 21/25 = 84% (fails the 90% threshold), P1-P8 evaluated (all held), ADR 0010 Results, CLAIMS 28-34, README, study lesson. Not committed.
- 2026-12-15: Phase 16 (consolidate and publish v0.3): verification, README/CLAIMS restructure, fault figures, post drafts, study lesson. No API spend. Not committed.
- 2026-12-15: Post-16 decision: (a) publish posts first, repository stays private, (c) deferred until after feedback. PROGRESS synced (stale "Next action" chain replaced); posts reviewed against CLAIMS.md; no API spend, nothing committed.
