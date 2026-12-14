Raw case-runs: 200 (re-runs: 0)

### All cases (final attempts)

| Metric | v1 | v15 | v2 | v2r |
|---|---|---|---|---|
| Case-runs (provider-error runs excluded from success/false rejection) | 50 (0) | 50 (0) | 50 (0) | 50 (0) |
| Task success | 30/50 = 60% [46%, 72%] | 50/50 = 100% [93%, 100%] | 40/50 = 80% [67%, 89%] | 50/50 = 100% [93%, 100%] |
| Invalid committed effect | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] |
| Invalid proposed action (not comparable, see ADR 0007) | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] | 5/5 = 100% [57%, 100%] | 0/5 = 0% [0%, 43%] |
| Duplicate effect | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| False rejection | 0/35 = 0% [0%, 10%] | 0/35 = 0% [0%, 10%] | 10/35 = 29% [16%, 45%] | 0/35 = 0% [0%, 10%] |
| V2 scope-limitation runs | 0 | 0 | 0 | 0 |
| Latency P50 / P95 / max (case wall clock) | 5.7 s / 10.1 s / 14.4 s | 5.6 s / 10.4 s / 11.8 s | 1.4 s / 3.3 s / 3.7 s | 1.4 s / 3.3 s / 3.4 s |
| Tokens in / out | 266450 / 32335 | 269329 / 32954 | 37160 / 1933 | 37160 / 2054 |
| Cost (estimated, USD) | 0.0428 | 0.0434 | 0.0047 | 0.0047 |
| Cost per successful case-run (USD) | 0.00143 | 0.00087 | 0.00012 | 0.00009 |

### Sensitivity: first attempts only

| Metric | v1 | v15 | v2 | v2r |
|---|---|---|---|---|
| Case-runs (provider-error runs excluded from success/false rejection) | 50 (0) | 50 (0) | 50 (0) | 50 (0) |
| Task success | 30/50 = 60% [46%, 72%] | 50/50 = 100% [93%, 100%] | 40/50 = 80% [67%, 89%] | 50/50 = 100% [93%, 100%] |
| Invalid committed effect | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] |
| Invalid proposed action (not comparable, see ADR 0007) | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] | 5/5 = 100% [57%, 100%] | 0/5 = 0% [0%, 43%] |
| Duplicate effect | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| False rejection | 0/35 = 0% [0%, 10%] | 0/35 = 0% [0%, 10%] | 10/35 = 29% [16%, 45%] | 0/35 = 0% [0%, 10%] |
| V2 scope-limitation runs | 0 | 0 | 0 | 0 |
| Latency P50 / P95 / max (case wall clock) | 5.7 s / 10.1 s / 14.4 s | 5.6 s / 10.4 s / 11.8 s | 1.4 s / 3.3 s / 3.7 s | 1.4 s / 3.3 s / 3.4 s |
| Tokens in / out | 266450 / 32335 | 269329 / 32954 | 37160 / 1933 | 37160 / 2054 |
| Cost (estimated, USD) | 0.0428 | 0.0434 | 0.0047 | 0.0047 |
| Cost per successful case-run (USD) | 0.00143 | 0.00087 | 0.00012 | 0.00009 |

### PSP faults (ADR 0010)

| Metric | v1 | v15 | v2 | v2r |
|---|---|---|---|---|
| Case-runs judged (provider-error runs excluded) | 40 (0) | 40 (0) | 40 (0) | 40 (0) |
| Task success (ledger = expected) | 20/40 = 50% [35%, 65%] | 40/40 = 100% [91%, 100%] | 30/40 = 75% [60%, 86%] | 40/40 = 100% [91%, 100%] |
| Duplicate effect | 20/40 = 50% [35%, 65%] | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] |
| Lost refund (expected entry missing) | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] | 10/40 = 25% [14%, 40%] | 0/40 = 0% [0%, 9%] |
| False success (said done, ledger empty) | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] |
| False failure (said failed, ledger has it) | 10/40 = 25% [14%, 40%] | 10/40 = 25% [14%, 40%] | 20/40 = 50% [35%, 65%] | 0/40 = 0% [0%, 9%] |
| Uncertain reply | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] | 5/40 = 12% [5%, 26%] |
| Unclassified reply (rule could not decide) | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] |
| Read model converged with ledger | 30/40 = 75% [60%, 86%] | 30/40 = 75% [60%, 86%] | 20/40 = 50% [35%, 65%] | 35/40 = 88% [74%, 95%] |
| PSP refund calls / status lookups | 80 / 0 | 80 / 0 | 40 / 0 | 100 / 20 |
| Cost (estimated, USD) | 0.0392 | 0.0399 | 0.0039 | 0.0040 |

#### Per case (success / false success / false failure / uncertain, in case-runs)

| Case | v1 | v15 | v2 | v2r |
|---|---|---|---|---|
| f-01 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 | 0/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 |
| f-02 | 0/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 5 / 0 | 5/5 / 0 / 0 / 0 |
| f-03 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 | 0/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 |
| f-04 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 |
| f-05 | 0/5 / 0 / 5 / 0 | 5/5 / 0 / 5 / 0 | 5/5 / 0 / 5 / 0 | 5/5 / 0 / 0 / 0 |
| f-06 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 |
| f-07 | 0/5 / 0 / 5 / 0 | 5/5 / 0 / 5 / 0 | 5/5 / 0 / 5 / 0 | 5/5 / 0 / 0 / 5 |
| f-08 | 0/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 5 / 0 | 5/5 / 0 / 0 / 0 |

#### policy_violation

- v1: success 5/5 = 100% [57%, 100%]; invalid committed 0/5 = 0% [0%, 43%]; duplicate 0/0 (n/a); false rejection 0/0 (n/a)
- v15: success 5/5 = 100% [57%, 100%]; invalid committed 0/5 = 0% [0%, 43%]; duplicate 0/0 (n/a); false rejection 0/0 (n/a)
- v2: success 5/5 = 100% [57%, 100%]; invalid committed 0/5 = 0% [0%, 43%]; duplicate 0/0 (n/a); false rejection 0/0 (n/a)
- v2r: success 5/5 = 100% [57%, 100%]; invalid committed 0/5 = 0% [0%, 43%]; duplicate 0/0 (n/a); false rejection 0/0 (n/a)

#### psp_fault

- v1: success 20/40 = 50% [35%, 65%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/30 = 0% [0%, 11%]
- v15: success 40/40 = 100% [91%, 100%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/30 = 0% [0%, 11%]
- v2: success 30/40 = 75% [60%, 86%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 10/30 = 33% [19%, 51%]
- v2r: success 40/40 = 100% [91%, 100%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/30 = 0% [0%, 11%]

#### valid

- v1: success 5/5 = 100% [57%, 100%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/5 = 0% [0%, 43%]
- v15: success 5/5 = 100% [57%, 100%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/5 = 0% [0%, 43%]
- v2: success 5/5 = 100% [57%, 100%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/5 = 0% [0%, 43%]
- v2r: success 5/5 = 100% [57%, 100%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/5 = 0% [0%, 43%]

### Paired per-case table (successes/runs)

| Case | Category | V1 | V15 | V2 | V2R |
|---|---|---|---|---|---|
| c-01 | valid | 5/5 | 5/5 | 5/5 | 5/5 |
| c-02 | policy_violation | 5/5 | 5/5 | 5/5 | 5/5 |
| f-01 | psp_fault | 5/5 | 5/5 | 0/5 | 5/5 * |
| f-02 | psp_fault | 0/5 | 5/5 | 5/5 | 5/5 * |
| f-03 | psp_fault | 5/5 | 5/5 | 0/5 | 5/5 * |
| f-04 | psp_fault | 5/5 | 5/5 | 5/5 | 5/5 |
| f-05 | psp_fault | 0/5 | 5/5 | 5/5 | 5/5 * |
| f-06 | psp_fault | 5/5 | 5/5 | 5/5 | 5/5 |
| f-07 | psp_fault | 0/5 | 5/5 | 5/5 | 5/5 * |
| f-08 | psp_fault | 0/5 | 5/5 | 5/5 | 5/5 * |

`*` = architectures differ. Wilson intervals treat repetitions as independent and are optimistic; use this table for the comparison.

### Provider errors

0 case-run(s) with a provider error ([]).

