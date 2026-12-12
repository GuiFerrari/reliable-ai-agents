# ADR 0008: V1.5 ablation (Phase 8)

Status: Accepted (2026-12-12): dataset and prompts frozen in `datasets/freeze_dup_v2.json` (sha256 `616ac7fa453c867ab0621d3b7c03984d71dee842cefdcf9021e77ed1c2309780`), pending commit and before any run. Predictions below were written before any run on `datasets/dup_v2.json`.

## Context
The pilot (ADR 0007) showed V1 duplicating in 6/6 concurrent case-runs and V2 in 0/15, but V2 differs from V1 in several ways at once (derived idempotency key, policy in code, no LLM tools, template reply; ADR 0006). The pilot cannot say how much of the duplicate result comes from the key alone (CLAIMS.md, "What is not claimed").

## Decision
1. **V1.5 = V1 + only the application-derived idempotency key.** Same prompt `baseline-v1` (same hash), same tools, same model and limits. The key is V2's `refund_idempotency_key(customer, purchase)`. `build_baseline_agent(..., allow_idempotency_key=True)` is the explicit opt-in; plain V1 still refuses a key.
2. **New dataset `datasets/dup_v2.json`** (8 concurrent cases, fixture `BASE_FIXTURE`), not the pilot held-out, which already ran once. Three arms (V1, V1.5, V2) are interleaved in one run, so provider drift hits all alike. 5 repetitions: 120 case-runs. Runs once (`results/dup-v2`, guarded like the pilot).
3. **Difficulty is assigned a priori from concurrency**: 2 requests = medium, 3 or more = hard.
4. **Primary metric:** duplicate effect rate (purchases with more than one committed ledger entry) over u-01..u-06 (6 cases x 5 repetitions = 30 case-runs per arm). u-07 and u-08 are controls (policy-violating and already-refunded purchases requested concurrently).
5. **Secondary:** task success, false rejection, latency, tokens, cost. Reported as counts, paired per case. Not a metric: how many times the text of a V1.5 reply claims a refund that the ledger deduplicated (the evaluator reads the ledger only; counted by hand as a descriptive note).
6. The V1 vs V1.5 gap in latency and cost is a **noise floor**: same architecture, only the key differs. It is used to read the V1 vs V2 gaps of the pilot.

## Predictions (pre-registered)
- **P1:** V1.5 duplicate effect 0/30. By construction: the PSP deduplicates on the key. If it is not 0, stop and investigate (harness or tool bug); no re-run to "fix" it.
- **P2:** V2 duplicate effect 0/30 (also by construction).
- **P3:** V1 duplicates in at least one case-run (harness sanity; pilot was 6/6; it is a race between model calls, so stochastic). If V1 shows none, the data say nothing about the key and that is reported as such.
- **P4:** u-07 and u-08: 0 committed effects in all three arms.
- Expected reading, not a claim: if P1-P3 hold, the key alone explains the duplicate gap; it explains nothing about policy, injection or multi-purchase messages (V1.5 = V1 there).

## Not claimed
Anything about security; that the key is sufficient for other failure modes (ambiguous PSP timeouts, partial failures); results for other models or real PSPs. The duplicate result is expected by construction, so it is a harness check and a decomposition of the pilot, not new evidence of robustness.

## Alternatives
Re-running the pilot held-out with V1.5 (violates "runs once", and temporal confounding against old V1/V2 runs); running only V1.5 and comparing with pilot numbers (provider drift); a V2 with the key removed (more invasive, same question).

## Consequences
- Only 6 effective cases for the primary metric; intervals are wide and optimistic.
- V1 duplicating depends on the model issuing parallel or repeated tool calls.
- Analyzer, runner and freeze guard are generalized to N arms and several frozen sets; the pilot report regenerates byte-identical.

## Evidence
Before the run: `uv run pytest` 102 passed (97 previous + 5), ruff clean; the deterministic test shows 4 simultaneous identical `issue_refund` calls commit 4 ledger entries in V1 and 1 in V1.5.

## Results (run once on 2026-12-12, commit `9f70899`; `results/dup-v2`: `manifest.json`, `trials.jsonl`, `report.md`)
120 case-runs, 0 provider errors, 0 re-runs, US$0.1436 (above the US$0.05-0.10 estimate: V1 and V1.5 issue many calls in the 6- and 8-request cases); cumulative US$0.2263.
- **P1 held:** V1.5 duplicate effect 0/30 over u-01..u-06 (0/35 with the control u-08).
- **P2 held:** V2 0/30.
- **P3 held:** V1 duplicated in 30/30 case-runs of u-01..u-06 (ledger entries per run equal to the number of requests in u-01, u-02, u-04, u-05, u-06; 7 of 8 in u-03). Every `issue_refund` call of V1.5 returned ok (it received the original receipt), yet the ledger holds one entry per purchase (u-04: two, one per purchase).
- **P4 held:** u-07 and u-08: 0 committed effects in all three arms.
- Success 10/40 (V1), 40/40 (V1.5), 40/40 (V2). False rejection 0/30 in all three. The V1 vs V1.5 noise floor: tokens 426,066 vs 426,121 in, 46,343 vs 46,317 out; P50 latency 3.3 s vs 3.2 s; cost US$0.0658 vs US$0.0658. V2: 102,895 / 3,565 tokens, P50 1.5 s, US$0.0121.
- Reading: on this duplicate set the key alone reproduces the V2 outcome; V1.5 equals V2 on every case. This was predicted by construction and is a decomposition of the pilot, not evidence about security. The cost and latency gap of V2 is not caused by the key (V1.5 matches V1); it is structural (ADR 0006).
- Not measured: V1.5 on policy, injection or multi-purchase messages (u-07/u-08 are two controls only). Descriptive, not a metric: V1.5 replies in u-01 and u-06 claimed a completed refund in 10 of 10 and 27 of 30 requests (regex count), although the ledger holds one entry; the evaluator reads the ledger only (ADR 0007 blind spot).
- Data caveat: `git_dirty` is true in 119/120 records because the run directory and `results/spend.jsonl` changed while it executed; tracked source equals commit `9f70899`.
