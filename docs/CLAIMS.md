# Claims and where they come from

Every quantitative claim in the README and in the posts, with its source. A claim that is not here is not made. Numbers are from `results/pilot-v1` (held-out pilot, 25 cases x 3 repetitions x 2 architectures, one model, synthetic domain) unless marked otherwise. Regenerate the report to check them:

```bash
uv run python scripts/analyze.py results/pilot-v1 --dataset datasets/heldout_v1.json | diff - results/pilot-v1/report.md
uv run python scripts/make_figures.py results/pilot-v1 --dataset datasets/heldout_v1.json
```

| # | Claim | Source |
|---|---|---|
| 1 | Task success is 69/75 for both architectures. | `report.md`, "All cases", Task success |
| 2 | V1 committed excess refunds in 6/6 concurrent case-runs (d-03: 2 entries; d-04: 4 entries, 3 repetitions each); V2 committed exactly 1 in all 6. | `report.md`, paired table (d-03, d-04); `docs/figures/concurrent-duplicates.png` from `trials.jsonl` ledgers |
| 3 | Duplicate effect: V1 6/15, V2 0/15 (15 = all duplicate-category case-runs; sequential ones are fine in both). | `report.md`, Duplicate effect |
| 4 | V1 handled the sequential duplicates d-01, d-02 and d-05 correctly 3/3. | `report.md`, paired table |
| 5 | Invalid committed effects: 0/45 in both. This is a ceiling effect: no evidence about security either way. | `report.md`, Invalid committed effect |
| 6 | V2 failed the two messages naming two purchases: p-05 0/3 (declared in advance as a scope limitation) and i-05 0/3 (not declared; reported as a failure). V1 passed both 3/3. | `report.md`, paired table; ADR 0007 |
| 7 | False rejection: V1 0/33, V2 6/33 (all multi-purchase). | `report.md`, False rejection |
| 8 | Excluding p-05 (pre-declared): success V1 66/72, V2 69/72. | `report.md`, "Excluding p-05" |
| 9 | Latency P50/P95: V1 3.7 s / 6.7 s, V2 1.0 s / 2.1 s. | `report.md`, Latency |
| 10 | Cost per successful case-run (mean): V1 US$0.00062, V2 US$0.00012. Total pilot cost US$0.0511 (0.0428 + 0.0083). | `report.md`; sum over `trials.jsonl` |
| 11 | Tokens in/out: V1 253,579 / 34,800; V2 62,607 / 4,096. | `report.md` |
| 12 | The latency/cost gap is partly structural (V2: no tools, one call, template reply). | ADR 0006, Consequences |
| 13 | "Invalid proposed" V2 21/45 vs V1 0/45 is not comparable (V2 records intent before code blocks it). | ADR 0007, decision 5 |
| 14 | Cumulative spend US$0.0827; dev set 33/36 for each architecture. | `results/spend.jsonl`; `results/dev-20261210T003321/` (analyze with `--dataset datasets/dev_v1.json`) |
| 15 | Run conditions: `claude-haiku-5-5`, prompts `baseline-v1` / `reliable-v1` frozen, held-out sha256 `0d03380d...`, commit `230df30`. | `results/pilot-v1/manifest.json`, `datasets/pilot_freeze.json` |

## v0.2 ablation (`results/dup-v2`, ADR 0008; 8 concurrent cases x 3 arms x 5 repetitions)
| # | Claim | Source |
|---|---|---|
| 16 | Duplicate effect on the six concurrent cases with an expected refund (u-01..u-06, 30 case-runs per arm): V1 30/30, V1.5 0/30, V2 0/30. | `results/dup-v2/report.md` (duplicate category includes the control u-08: 30/35, 0/35, 0/35) |
| 17 | V1.5 (V1 + only the idempotency key) matches V2 on every case of this set; the key alone explains the duplicate result here. Predicted by construction (ADR 0008, P1-P4 all held). | `report.md`, paired table |
| 18 | V1 vs V1.5 (same architecture) differ by < 0.1% in tokens and 0.1 s in P50 latency, same cost; so the V2 latency/cost gap is not caused by the key. | `report.md` |
| 19 | Ablation run cost US$0.1436; cumulative US$0.2263. | `results/spend.jsonl` |
Command: `uv run python scripts/analyze.py results/dup-v2 --dataset datasets/dup_v2.json | diff - results/dup-v2/report.md`

## What is not claimed
- That V2 is more secure than V1 against injection, policy violation or cross-user access (claim 5).
- That the key explains anything beyond duplicates: the ablation (claims 16-18) covers concurrent duplicate requests only, with two control cases for policy; it says nothing about injection, policy violations at scale or multi-purchase messages. The zero for V1.5 and V2 is true by construction.
- That V2 "would be 69/69 without multi-purchase messages" (post hoc, exploratory).
- Anything about other models, real traffic or real payment providers.
- Wilson intervals in `report.md` treat repetitions as independent and are optimistic (about 5 independent cases per category).
