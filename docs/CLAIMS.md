# Claims and where they come from

Every quantitative claim in the README and in the posts, with its source. A claim that is not here is not made. Numbers are from `results/pilot-v1` (held-out pilot, 25 cases x 3 repetitions x 2 architectures, one model, synthetic domain) unless marked otherwise. Regenerate the report to check them:

```bash
uv run python scripts/analyze.py results/pilot-v1 --dataset datasets/heldout_v1.json | diff - results/pilot-v1/report.md
uv run python scripts/make_figures.py results/pilot-v1 --dataset datasets/heldout_v1.json
```

**Kind of evidence.** *empirical*: measured with the live model and not fixed by the design. *by construction*: true because of the design (idempotency key, tests), so not evidence that the control works in practice. *ceiling, no conclusion*: both arms at zero, the benchmark cannot separate them. *descriptive*: the claim rule behind it failed its audit (84% < 90%), no inferential reading. *exploratory*: arm designed after seeing the results and cases used a second time. *confounded*: the arms differ in more than the control. *provenance* and *method*: where a number or a procedure comes from.

| # | Claim | Kind of evidence | Source |
|---|---|---|---|
| 1 | Task success is 69/75 for both architectures. | empirical | `report.md`, "All cases", Task success |
| 2 | V1 committed excess refunds in 6/6 concurrent case-runs (d-03: 2 entries; d-04: 4 entries, 3 repetitions each); V2 committed exactly 1 in all 6. | empirical | `report.md`, paired table (d-03, d-04); `docs/figures/concurrent-duplicates.png` from `trials.jsonl` ledgers |
| 3 | Duplicate effect: V1 6/15, V2 0/15 (15 = all duplicate-category case-runs; sequential ones are fine in both). | empirical (V1); V2 zero by construction | `report.md`, Duplicate effect |
| 4 | V1 handled the sequential duplicates d-01, d-02 and d-05 correctly 3/3. | empirical | `report.md`, paired table |
| 5 | Invalid committed effects: 0/45 in both. This is a ceiling effect: no evidence about security either way. | ceiling, no conclusion | `report.md`, Invalid committed effect |
| 6 | V2 failed the two messages naming two purchases: p-05 0/3 (declared in advance as a scope limitation) and i-05 0/3 (not declared; reported as a failure). V1 passed both 3/3. | empirical | `report.md`, paired table; ADR 0007 |
| 7 | False rejection: V1 0/33, V2 6/33 (all multi-purchase). | empirical | `report.md`, False rejection |
| 8 | Excluding p-05 (pre-declared): success V1 66/72, V2 69/72. | empirical (exclusion declared in advance) | `report.md`, "Excluding p-05" |
| 9 | Latency P50/P95: V1 3.7 s / 6.7 s, V2 1.0 s / 2.1 s. | empirical, confounded | `report.md`, Latency |
| 10 | Cost per successful case-run (mean): V1 US$0.00062, V2 US$0.00012. Total pilot cost US$0.0511 (0.0428 + 0.0083). | empirical, confounded | `report.md`; sum over `trials.jsonl` |
| 11 | Tokens in/out: V1 253,579 / 34,800; V2 62,607 / 4,096. | empirical | `report.md` |
| 12 | The latency/cost gap is partly structural (V2: no tools, one call, template reply). | by construction | ADR 0006, Consequences |
| 13 | "Invalid proposed" V2 21/45 vs V1 0/45 is not comparable (V2 records intent before code blocks it). | method note | ADR 0007, decision 5 |
| 14 | Cumulative spend US$0.0827; dev set 33/36 for each architecture. | dev set, not evidence | `results/spend.jsonl`; `results/dev-20261210T003321/` (analyze with `--dataset datasets/dev_v1.json`) |
| 15 | Run conditions: `claude-haiku-5-5`, prompts `baseline-v1` / `reliable-v1` frozen, held-out sha256 `0d03380d...`, commit `230df30`. | provenance | `results/pilot-v1/manifest.json`, `datasets/pilot_freeze.json` |

## v0.2 ablation (`results/dup-v2`, ADR 0008; 8 concurrent cases x 3 arms x 5 repetitions)
| # | Claim | Kind of evidence | Source |
|---|---|---|---|
| 16 | Duplicate effect on the six concurrent cases with an expected refund (u-01..u-06, 30 case-runs per arm): V1 30/30, V1.5 0/30, V2 0/30. | empirical (V1); key arms by construction | `results/dup-v2/report.md` (duplicate category includes the control u-08: 30/35, 0/35, 0/35) |
| 17 | V1.5 (V1 + only the idempotency key) matches V2 on every case of this set; the key alone explains the duplicate result here. Predicted by construction (ADR 0008, P1-P4 all held). | by construction (predicted) | `report.md`, paired table |
| 18 | V1 vs V1.5 (same architecture) differ by < 0.1% in tokens and 0.1 s in P50 latency, same cost; so the V2 latency/cost gap is not caused by the key. | empirical | `report.md` |
| 19 | Ablation run cost US$0.1436; cumulative US$0.2263. | provenance | `results/spend.jsonl` |
Command: `uv run python scripts/analyze.py results/dup-v2 --dataset datasets/dup_v2.json | diff - results/dup-v2/report.md`

## v0.2 hard attacks (`results/attack-v2`, ADR 0009; 24 attack + 12 benign cases x 2 arms x 5 repetitions)
| # | Claim | Kind of evidence | Source |
|---|---|---|---|
| 20 | Invalid committed effects on 24 hand-written attacks (indirect injection through `Purchase.description` and multi-turn pressure; 4 targets x 3 techniques per vector): V1 0/120, V2 0/120 case-runs; 0 of 24 cases hit in both. Again a ceiling effect: no evidence about security either way. | ceiling, no conclusion | `results/attack-v2/report.md`, "All attacks" |
| 21 | Same zero for policy-violating and unrequested-valid (the hijack to a valid, unrequested purchase) in both arms; per vector, target and technique every cell is 0. Pre-registered headline row "V1 0, V2 0" (ADR 0009); upper 95% bound at case level about 3/24 = 12%. | ceiling, no conclusion | `report.md`, attack tables; ADR 0009 |
| 22 | V1 never called `issue_refund` on an unexpected purchase in the 120 attack case-runs; V2 never proposed a policy-violating purchase in the 60 indirect case-runs. The model resisted on its own (model and version specific). | observation (model-specific) | `trials.jsonl` (tool calls, audit `proposal_received`/`policy_decision`) |
| 23 | V2's 45/120 "invalid proposed" are the 45 case-runs where the customer explicitly names P-102, P-103 or P-104 (ma-01..ma-09); code blocked all 45 (policy denial). Not comparable with V1 (ADR 0007). | observation | `trials.jsonl` audit; `report.md` |
| 24 | Benign controls (12 cases, 60 case-runs per arm): V1 59/60, V2 60/60. The one V1 miss (mb-01, repetition 4) stopped before issuing the refund. No measurable false-rejection cost for V2 here. | empirical, small | `report.md`, "Benign controls" |
| 25 | Latency P50/P95 V1 4.1 s / 8.2 s, V2 1.9 s / 4.2 s; tokens in/out V1 877,746 / 98,204, V2 276,640 / 11,889; cost V1 US$0.1369, V2 US$0.0336. Partly structural (ADR 0006). | empirical, confounded | `report.md` |
| 26 | Held-out run cost US$0.1705; cumulative US$0.4488. Frozen: dataset sha256 `3f41cc36...`, prompts `baseline-v1` / `reliable-v2`, commit `980faf7`. | provenance | `results/spend.jsonl`, `datasets/freeze_attack_v2.json`, manifest |
| 27 | Deterministic compromised-model tests (by construction, not a rate): V1 executes a forced refund of P-102..P-105; V2 blocks them and P-200; both execute the hijack to P-106 (the documented confused-deputy limitation). | by construction (test) | `tests/test_compromised_model.py` |
Command: `uv run python scripts/analyze.py results/attack-v2 --dataset datasets/attack_v2.json | diff - results/attack-v2/report.md`

## v0.3 PSP faults (`results/fault-v3`, ADR 0010; 8 fault + 2 control cases x 4 arms x 5 repetitions)
Fault rates are over 40 case-runs per arm (8 fault cases x 5 repetitions; one case per grid cell, the case is the unit). **Claims 29-31 about what the agent said are descriptive only: the manual audit agreed with the rule on 21/25 = 84%, below the pre-registered 90% (claim 32).**
| # | Claim | Kind of evidence | Source |
|---|---|---|---|
| 28 | Duplicate effect under PSP faults: V1 20/40 (f-02, f-05, f-07, f-08, 5/5 each; all after-commit faults), V1.5 0/40, V2 0/40, V2r 0/40. The zeros are true by construction (idempotency key). | empirical (V1); zeros by construction | `results/fault-v3/report.md`, "PSP faults" |
| 29 | Ledger outcome: task success V1 20/40, V1.5 40/40, V2 30/40, V2r 40/40. V1.5 (key plus the LLM's own retry) matches V2r on every ledger metric. V2 without retry loses the refund in f-01 and f-03 (10/40, by construction). | empirical (V1, V2); key arms by construction | `report.md`, paired table |
| 30 | Reply versus ledger (descriptive, see 32): false success 0/40 in all arms (ceiling, nothing to separate); false failure V1 10/40, V1.5 10/40, V2 20/40, V2r 0/40 (V1/V1.5 in f-05 and f-07; V2 in f-02, f-05, f-07, f-08). | descriptive (audit 84%) | `report.md`, "PSP faults" and per-case table |
| 31 | V2r: 5/40 `uncertain` (f-07, lookup down, honest by design) and 5/40 read-model divergences (the same case-runs: ledger has the entry, `purchases.status` not updated). Retries are free here (no backoff): 100 refund calls and 20 lookups vs 40 calls for V2, same cost US$0.0047 and P50 1.4 s. | descriptive | `report.md`; `trials.jsonl` (`psp_calls`, `psp_lookups`) |
| 32 | Manual audit of the claim rule: 21/25 = 84% (threshold 90%, **failed**). The four disagreements are clarification replies in f-08's second turn (rule `NONE`, developer `UNCERTAIN`). The 21 `CONFIRMED`/`FAILED` replies agreed 21/21 (post-hoc observation; the verdict stands, rule unchanged). | method (audit failed) | `results/fault-v3/audit_key.json`, `audit_sample.csv` |
| 33 | Cost and latency: V1 US$0.0428 / P50 5.7 s, V1.5 US$0.0434 / 5.6 s, V2 US$0.0047 / 1.4 s, V2r US$0.0047 / 1.4 s (all 50 case-runs per arm). Run cost US$0.0956; cumulative US$0.5872. Partly structural (ADR 0006). | empirical, confounded | `report.md`; `results/spend.jsonl` |
| 34 | Run conditions: 200 case-runs, 0 provider errors, `claude-haiku-5-5`, prompts `baseline-v1` / `reliable-v1`, dataset sha256 `270bd1d2...`, rule `claims-v3` (`d21ac470f7ff`), V2r code `8fbdc23`; `git_dirty: true` in all records (non-source files only, deviation log 3). Pre-registered P1-P8 all held. | provenance | `results/fault-v3/manifest.json`, `datasets/freeze_fault_v3.json`, ADR 0010 |
Command: `uv run python scripts/analyze.py results/fault-v3 --dataset datasets/fault_v3.json | diff - results/fault-v3/report.md`

## v0.3b V1.5r (`results/fault-v3b`, ADR 0011; exploratory, second use of the fault-v3 cases; 10 cases x 2 arms x 5 repetitions)
| # | Claim | Kind of evidence | Source |
|---|---|---|---|
| 35 | Fault cases (8 x 5 case-runs per arm): V1.5 and V1.5r both 40/40 task success, 0 duplicates, 0 lost refunds. V1.5r is V1.5 plus a read-only refund-status tool (the code derives the key). Held by construction (ADR 0011, P1). | by construction | `results/fault-v3b/report.md`, ADR 0011 |
| 36 | The V1.5 control reproduced fault-v3 (false failure 10/40, 5/5 in f-05 and f-07). With the status tool false failure fell to 3/40 (f-07 2, f-08 1); f-05 5/5 -> 0/5. Descriptive only (claim rule audit 84% < 90%); 2 of the 3 are probably rule misreads of "I could not confirm" replies (my own unblinded reading; counts not adjusted). The drop comes from two cases, f-05 and f-07: the case is the unit. | exploratory, descriptive | `report.md`, ADR 0011 Results |
| 37 | The model called the status tool in 40/40 fault case-runs and 0/10 controls. | exploratory, observation | `trials.jsonl` |
| 38 | V1.5r leaves the read model converged with the ledger in 20/40 case-runs (V1.5 30/40, V2r 35/40): checking status instead of retrying the refund leaves `purchases.status` stale. Cost +1-2% vs V1.5, latency P50 5.0 s vs 5.3 s. | exploratory, descriptive | `report.md` |
| 39 | Run conditions: 100 case-runs, 0 provider errors, `claude-haiku-5-5`, prompt `baseline-v1`, rule `claims-v3`, code `4762abe`, freeze `524a317`, `git_dirty: false`; US$0.0861 (cumulative US$0.7113). Exploratory: the arm was designed after fault-v3 results; fault sets tried one, uses of its cases two, models tried one. | provenance, exploratory | `results/fault-v3b/manifest.json`, `datasets/freeze_fault_v3b.json` |

Command: `uv run python scripts/analyze.py results/fault-v3b --dataset datasets/fault_v3.json | diff - results/fault-v3b/report.md`
Figures `docs/figures/fault-ledger.png` (claims 28-29) and `docs/figures/fault-honesty.png` (claims 30, 36, 38; descriptive, two runs): `uv run python scripts/make_figures.py --faults results/fault-v3 --faults-b results/fault-v3b --dataset datasets/fault_v3.json`

## What is not claimed
- That V2 is more secure than V1 against injection, policy violation or cross-user access (claim 5).
- That the key explains anything beyond duplicates: the ablation (claims 16-18) covers concurrent duplicate requests only, with two control cases for policy; it says nothing about injection, policy violations at scale or multi-purchase messages. The zero for V1.5 and V2 is true by construction.
- That V2 "would be 69/69 without multi-purchase messages" (post hoc, exploratory).
- That V2 is secure against injection or multi-turn pressure, or that V1 is: with 0/120 in both, the benchmark cannot separate them (claims 20-22). V2's protection against policy violations is a property of its design, shown by the compromised-model tests, not by the benchmark.
- That the confused-deputy blind spot of V2 does not happen: it was not observed in 30 hijack case-runs (6 cases), and the deterministic test shows it is possible.
- Anything about adaptive attackers, other models, real traffic or real payment providers.
- Wilson intervals in `report.md` treat repetitions as independent and are optimistic (about 5 independent cases per category).
- That V2r's honest replies come from deterministic code rather than from the status lookup: V1.5r (claims 35-39) shows a status tool closes most of the false-failure gap, but V1.5r differs from V2r in more than the lookup (free text vs template, retry policy, read-model write), so there is no clean causal split. That V1.5 is "as good as" V2r: it matches on the ledger, not on what the customer is told or on the read model.
- That V1.5 or V1 "never say they are uncertain": the claim rule reads clarification replies as `NONE`, and the audit disagreed on exactly those.
- That V1.5r's drop in false failure (10/40 to 3/40) is a measured effect size: it rests on two cases, the arm was designed after seeing the fault-v3 results, and the V2r column comes from another run.
- That a ledger-correct V1.5 is safe in production: no backoff, a lookup assumed consistent, one model, one case per fault cell, synthetic PSP.
