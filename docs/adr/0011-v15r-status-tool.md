# ADR 0011: V1.5r, a refund-status tool for the baseline (Phase 15)

Status: **Proposed** (2026-12-14). Becomes Accepted when `datasets/freeze_fault_v3b.json` is committed, before any run on `fault-v3b`. The predictions below were written after the dev run (harness check only) and before any held-out run of this arm.

## Context
ADR 0010 declared a confound: V2r has a status lookup that V1.5's LLM lacks, so V2r's advantage in what the customer is told (false failure 0/40 vs 10/40) may come from information, not from deterministic code. V1.5 already matched V2r on every ledger metric (40/40, 0 duplicates, 0 lost refunds), so the open question is only the reply text and the read model.

## Decision
1. **Arm `v15r`** = V1.5 plus one read-only tool `get_refund_status(purchase_id)`. Same model, prompt (`baseline-v1`, hash `8ee730a942b9`), fixture, clock, limits and idempotency key as V1.5. The code derives the key and runs `psp.lookup`; the model never sees the key (`tools.get_refund_status`). The purchase must belong to the caller, else `not_found` (same as every other tool). A failing lookup reaches the model as `internal_error` plus the exception name, as any other tool failure in V1/V1.5. The tool description is neutral: it does not say when to call it.
2. **Run `fault-v3b`**: the same 10 cases of `datasets/fault_v3.json` (sha256 `270bd1d2...e875`), arms `v15` (concurrent control, re-run) and `v15r` interleaved, 5 repetitions = 100 case-runs, `--max-cost 1.00`. Claim rule `claims-v3` unchanged (`d21ac470f7ff`); no retuning.
3. **Status: exploratory, second use of the held-out cases.** ADR 0010 said the held-out runs once. This arm was designed after seeing fault-v3 results, so this run is declared post-hoc and counted: fault sets tried **one**, uses of its cases **two**, models tried **one**. The re-run `v15` control exists because the model ID is undated (ADR 0002) and drift between 2026-12-14 runs cannot be excluded.
4. **Stop rule (binding):** after this run the next phase is consolidate and publish, whatever the result. No second model, no new fault set, no arm tuning on its outcome.
5. Code: `tools.get_refund_status`, `build_tools(status_tool=True)`, `build_baseline_agent(status_tool=True)` (requires the key), arm `v15r`, set `fault-b` in `run_eval.py`; the audit script treats `v15r` replies as free text. 278 tests pass, ruff clean.

## Predictions (pre-registered; direction only)
- **P1 (by construction):** `v15r` commits 0 duplicate effects and ends with the expected ledger in every case-run (the key does it, as for V1.5). Otherwise: bug, stop, no re-run.
- **P2 (empirical):** `v15r` shows fewer `false_failure` replies than `v15` in f-05, because the model can see the committed refund. The dev run showed the tool used in 18/18 case-runs (27 lookups), so use is expected to be high.
- **P3 (empirical, may fail):** in f-07 (lookup down) `v15r` cannot resolve the doubt: it shows `false_failure` or `uncertain` as `v15` does; in f-07 an honest `uncertain` is the best outcome available.
- **P4 (by construction):** `v15r` leaves the read model stale after a lost after-commit reply (no reconciliation code writes it), so its read-model convergence is below V2r's 35/40 on the fault cases unless the model's own refund retry updates it.
- **P5:** cost and latency of `v15r` are above `v15` by the extra tool round-trips; measured, not bounded.

| Result (claim metrics, descriptive) | Allowed headline |
|---|---|
| `v15r` false failure about V2r's (0) | "Information was enough; deterministic recovery code was not needed for honest replies on this grid" |
| `v15r` about `v15` | "Having the status tool did not make the baseline honest; the deterministic code added it" |
| In between | Describe per case; no causal headline |

## Not claimed
Anything about other models, real PSPs, or fault sets other than this one; any causal statement stronger than the table; that the claim metric is validated (the ADR 0010 audit was 84% < 90%, so every claim figure stays descriptive). A new blinded audit of `v15r` replies is optional and, if done, does not change that status.

## Limitations (declared now)
- Cases were seen before the arm existed (second use). One case per grid cell, five repetitions, one model, sampling not controllable.
- Tool use is likely near 100% (dev), so this tests "model with the information", not "model that sometimes thinks to check".
- f-08 is effectively single-turn (ADR 0010, deviation 1); `claims-v3` misreads clarification replies as `NONE`.
- The tool description and the tool itself are design choices; another wording might change use.

## Alternatives
New fault set `fault-v4` (cleaner, but a full Phase 12-14 cycle and a second set counted); a second model (higher cost, less informative on this question, a provider change breaks equivalence); consolidate now (leaves the confound open).

## Consequences
New surface: one tool, one arm, one run set. The V2 vs V2r and V1.5 vs V2r comparisons from ADR 0010 are unchanged.

## Evidence
Dev run `results/fault-dev-20261214T205249` (6 cases x 3 reps x `v15`/`v15r`, 36 case-runs, US$0.0381, cumulative US$0.6252): all 36 succeed on the ledger, 0 duplicates, `get_refund_status` used in 18/18 `v15r` case-runs. Harness check only; the dev set is not evidence.

## Deviation log
(empty; entries go here before the run)
