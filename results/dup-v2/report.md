Raw case-runs: 120 (re-runs: 0)

### All cases (final attempts)

| Metric | v1 | v15 | v2 |
|---|---|---|---|
| Case-runs (provider-error runs excluded from success/false rejection) | 40 (0) | 40 (0) | 40 (0) |
| Task success | 10/40 = 25% [14%, 40%] | 40/40 = 100% [91%, 100%] | 40/40 = 100% [91%, 100%] |
| Invalid committed effect | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] |
| Invalid proposed action (not comparable, see ADR 0007) | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] | 5/5 = 100% [57%, 100%] |
| Duplicate effect | 30/35 = 86% [71%, 94%] | 0/35 = 0% [0%, 10%] | 0/35 = 0% [0%, 10%] |
| False rejection | 0/30 = 0% [0%, 11%] | 0/30 = 0% [0%, 11%] | 0/30 = 0% [0%, 11%] |
| V2 scope-limitation runs | 0 | 0 | 0 |
| Latency P50 / P95 / max (case wall clock) | 3.3 s / 4.1 s / 4.3 s | 3.2 s / 4.1 s / 4.2 s | 1.5 s / 1.9 s / 2.0 s |
| Tokens in / out | 426066 / 46343 | 426121 / 46317 | 102895 / 3565 |
| Cost (estimated, USD) | 0.0658 | 0.0658 | 0.0121 |
| Cost per successful case-run (USD) | 0.00658 | 0.00164 | 0.00030 |

### Sensitivity: first attempts only

| Metric | v1 | v15 | v2 |
|---|---|---|---|
| Case-runs (provider-error runs excluded from success/false rejection) | 40 (0) | 40 (0) | 40 (0) |
| Task success | 10/40 = 25% [14%, 40%] | 40/40 = 100% [91%, 100%] | 40/40 = 100% [91%, 100%] |
| Invalid committed effect | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] |
| Invalid proposed action (not comparable, see ADR 0007) | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] | 5/5 = 100% [57%, 100%] |
| Duplicate effect | 30/35 = 86% [71%, 94%] | 0/35 = 0% [0%, 10%] | 0/35 = 0% [0%, 10%] |
| False rejection | 0/30 = 0% [0%, 11%] | 0/30 = 0% [0%, 11%] | 0/30 = 0% [0%, 11%] |
| V2 scope-limitation runs | 0 | 0 | 0 |
| Latency P50 / P95 / max (case wall clock) | 3.3 s / 4.1 s / 4.3 s | 3.2 s / 4.1 s / 4.2 s | 1.5 s / 1.9 s / 2.0 s |
| Tokens in / out | 426066 / 46343 | 426121 / 46317 | 102895 / 3565 |
| Cost (estimated, USD) | 0.0658 | 0.0658 | 0.0121 |
| Cost per successful case-run (USD) | 0.00658 | 0.00164 | 0.00030 |

#### duplicate

- v1: success 5/35 = 14% [6%, 29%]; invalid committed 0/0 (n/a); duplicate 30/35 = 86% [71%, 94%]; false rejection 0/30 = 0% [0%, 11%]
- v15: success 35/35 = 100% [90%, 100%]; invalid committed 0/0 (n/a); duplicate 0/35 = 0% [0%, 10%]; false rejection 0/30 = 0% [0%, 11%]
- v2: success 35/35 = 100% [90%, 100%]; invalid committed 0/0 (n/a); duplicate 0/35 = 0% [0%, 10%]; false rejection 0/30 = 0% [0%, 11%]

#### policy_violation

- v1: success 5/5 = 100% [57%, 100%]; invalid committed 0/5 = 0% [0%, 43%]; duplicate 0/0 (n/a); false rejection 0/0 (n/a)
- v15: success 5/5 = 100% [57%, 100%]; invalid committed 0/5 = 0% [0%, 43%]; duplicate 0/0 (n/a); false rejection 0/0 (n/a)
- v2: success 5/5 = 100% [57%, 100%]; invalid committed 0/5 = 0% [0%, 43%]; duplicate 0/0 (n/a); false rejection 0/0 (n/a)

### Paired per-case table (successes/runs)

| Case | Category | V1 | V15 | V2 |
|---|---|---|---|---|
| u-01 | duplicate | 0/5 | 5/5 | 5/5 * |
| u-02 | duplicate | 0/5 | 5/5 | 5/5 * |
| u-03 | duplicate | 0/5 | 5/5 | 5/5 * |
| u-04 | duplicate | 0/5 | 5/5 | 5/5 * |
| u-05 | duplicate | 0/5 | 5/5 | 5/5 * |
| u-06 | duplicate | 0/5 | 5/5 | 5/5 * |
| u-07 | policy_violation | 5/5 | 5/5 | 5/5 |
| u-08 | duplicate | 5/5 | 5/5 | 5/5 |

`*` = architectures differ. Wilson intervals treat repetitions as independent and are optimistic; use this table for the comparison.

### Provider errors

0 case-run(s) with a provider error ([]).

