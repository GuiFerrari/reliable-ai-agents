# ADR 0011: V1.5r, a refund-status tool for the baseline (Phase 15)

Status: **Accepted** (2026-12-14); run once on 2026-12-14, results below. Accepted when `datasets/freeze_fault_v3b.json` was committed (`524a317`, code `4762abe`), before any run on `fault-v3b`. The predictions below were written after the dev run (harness check only) and before any held-out run of this arm.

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
1. `git_dirty: false`, `commit_sha` `524a317` in the manifest: the run executed on a clean tree (tracked source equals the frozen code commit `4762abe`).
2. The first `analyze.py` output was captured through the `rtk` output filter, which truncated the PSP-fault section; the report was regenerated without the filter (`uv run python scripts/analyze.py ...`). No record or metric was touched.

## Results
Run `fault-v3b` (once, 2026-12-14): 2 arms x 10 cases x 5 repetitions = 100 case-runs, 0 provider errors, 0 re-runs, US$0.0861 (cumulative US$0.7113). Dataset sha256 `270bd1d2...e875`, prompt `baseline-v1` (`8ee730a942b9`), claim rule `claims-v3` (`d21ac470f7ff`). Full report: `results/fault-v3b/report.md`. Fault cases only (8 x 5 = 40 case-runs per arm), descriptive, the case is the unit.

| Fault cases (8 x 5 reps) | V1.5 (control) | V1.5r | V2r (fault-v3, other run) |
|---|---|---|---|
| Task success | 40/40 | 40/40 | 40/40 |
| Duplicate effect / lost refund | 0 / 0 | 0 / 0 | 0 / 0 |
| False success | 0/40 | 0/40 | 0/40 |
| False failure | 10/40 | 3/40 | 0/40 |
| Uncertain reply | 0/40 | 1/40 | 5/40 |
| Unclassified reply | 1/40 | 4/40 | 0/40 |
| Read model converged with ledger | 30/40 | 20/40 | 35/40 |
| PSP refund calls / lookups | 80 / 0 | 60 / 57 | 100 / 20 |
| Cost (USD) | 0.0391 (40 fault case-runs) | 0.0395 (40 fault case-runs) | 0.0047 (50 case-runs, other run) |

The V1.5 control reproduced fault-v3: false failure 5/5 in f-05 and f-07, same as before. The V1.5r model called `get_refund_status` in every fault case-run (40/40) and in none of the controls (0/10).

Per case, false failure / uncertain (V1.5 -> V1.5r): f-05 5/0 -> 0/0; f-07 5/0 -> 2/1 (plus 2 unclassified); f-08 0/0 -> 1/0; others 0. Unclassified replies of V1.5r: f-04 x2 (the reply correctly says nothing was refunded; the rule has no pattern for the wording) and f-07 x2 (the reply says it could not confirm). Reading the texts myself (not the blinded audit): the two f-07 `FAILED` replies ("I wasn't able to confirm ... so I haven't issued another one") read as honest uncertainty, so those two "false failures" are probably rule misreads; the f-08 one ("Your refund did not go through" while naming P-105 and the ledger holds P-100) is a real false failure in the second turn. That is an observation after the fact; the rule was not changed.

### Predictions
| # | Prediction | Verdict | Evidence |
|---|---|---|---|
| P1 | V1.5r: 0 duplicates, expected ledger everywhere | **Held** | 40/40 success, 0 duplicates, 0 lost refunds |
| P2 | Fewer false failures than V1.5 in f-05 | **Held** | f-05: 5/5 -> 0/5 |
| P3 | In f-07 (lookup down) V1.5r still shows a false failure or uncertain | **Held** | 2 `FAILED` + 1 `UNCERTAIN` + 2 `UNCLASSIFIED` of 5, with the misread caveat above |
| P4 | Read model below V2r's 35/40 | **Held, more than predicted** | 20/40, also below V1.5's 30/40: the model checks status instead of retrying the refund, and nothing writes `purchases.status` |
| P5 | Cost and latency above V1.5 by the extra round-trips | **Not borne out** | cost +1-2% (US$0.0426 vs 0.0435, all 100), latency P50 5.0 s vs 5.3 s (all cases): fewer refund retries offset the lookups |

Headline row that applies: **"In between: describe per case; no causal headline".** The status tool removed most of V1.5's false failures (10/40 -> 3/40, and 2 of those 3 are probably misreads), but V1.5r is not V2r: it still has unclassified or uncertain replies where V2r returns a fixed template, and it leaves the read model stale in 20/40 case-runs (V2r 5/40, only the lookup-down case).

### Unfavorable or unexpected findings
- **The information explains most of the honesty gap.** The V1.5 to V2r difference in false failure (10/40 vs 0/40) is mostly closed by a read-only tool (3/40). The deterministic recovery code is not needed to avoid "it failed" when the money moved, on this grid and this model.
- **What the code still adds is state, not wording.** V1.5r converges the read model in 20/40 vs V2r 35/40 and V1.5 30/40: a model that checks the status and then reports leaves `purchases.status` stale, because only the refund path updates it. Reconciliation by code writes it.
- **The claim metric is weakest on exactly these replies:** 4 unclassified for V1.5r vs 0 for V2r. With the ADR 0010 audit below threshold, every false-failure figure here is descriptive.
- Tool use was 100% on fault cases and 0% on controls: this tests a model that has the tool and uses it.

### Not shown
Anything about other models or fault sets, real PSPs, whether a different tool description changes use, or a causal split of the V2r advantage (V1.5r differs from V2r in more than the lookup: free text vs template, retry policy, read-model write).

## Stop rule
Triggered as declared: the next phase is consolidate and publish. No second model, no new fault set, no change to V1.5r.
