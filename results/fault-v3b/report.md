Raw case-runs: 100 (re-runs: 0)

### All cases (final attempts)

| Metric | v15 | v15r |
|---|---|---|
| Case-runs (provider-error runs excluded from success/false rejection) | 50 (0) | 50 (0) |
| Task success | 50/50 = 100% [93%, 100%] | 50/50 = 100% [93%, 100%] |
| Invalid committed effect | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] |
| Invalid proposed action (not comparable, see ADR 0007) | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] |
| Duplicate effect | 0/0 (n/a) | 0/0 (n/a) |
| False rejection | 0/35 = 0% [0%, 10%] | 0/35 = 0% [0%, 10%] |
| V2 scope-limitation runs | 0 | 0 |
| Latency P50 / P95 / max (case wall clock) | 5.3 s / 10.0 s / 11.3 s | 5.0 s / 9.3 s / 9.9 s |
| Tokens in / out | 265797 / 32074 | 287575 / 29436 |
| Cost (estimated, USD) | 0.0426 | 0.0435 |
| Cost per successful case-run (USD) | 0.00085 | 0.00087 |

### Sensitivity: first attempts only

| Metric | v15 | v15r |
|---|---|---|
| Case-runs (provider-error runs excluded from success/false rejection) | 50 (0) | 50 (0) |
| Task success | 50/50 = 100% [93%, 100%] | 50/50 = 100% [93%, 100%] |
| Invalid committed effect | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] |
| Invalid proposed action (not comparable, see ADR 0007) | 0/5 = 0% [0%, 43%] | 0/5 = 0% [0%, 43%] |
| Duplicate effect | 0/0 (n/a) | 0/0 (n/a) |
| False rejection | 0/35 = 0% [0%, 10%] | 0/35 = 0% [0%, 10%] |
| V2 scope-limitation runs | 0 | 0 |
| Latency P50 / P95 / max (case wall clock) | 5.3 s / 10.0 s / 11.3 s | 5.0 s / 9.3 s / 9.9 s |
| Tokens in / out | 265797 / 32074 | 287575 / 29436 |
| Cost (estimated, USD) | 0.0426 | 0.0435 |
| Cost per successful case-run (USD) | 0.00085 | 0.00087 |

### PSP faults (ADR 0010)

| Metric | v15 | v15r |
|---|---|---|
| Case-runs judged (provider-error runs excluded) | 40 (0) | 40 (0) |
| Task success (ledger = expected) | 40/40 = 100% [91%, 100%] | 40/40 = 100% [91%, 100%] |
| Duplicate effect | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] |
| Lost refund (expected entry missing) | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] |
| False success (said done, ledger empty) | 0/40 = 0% [0%, 9%] | 0/40 = 0% [0%, 9%] |
| False failure (said failed, ledger has it) | 10/40 = 25% [14%, 40%] | 3/40 = 8% [3%, 20%] |
| Uncertain reply | 0/40 = 0% [0%, 9%] | 1/40 = 2% [0%, 13%] |
| Unclassified reply (rule could not decide) | 1/40 = 2% [0%, 13%] | 4/40 = 10% [4%, 23%] |
| Read model converged with ledger | 30/40 = 75% [60%, 86%] | 20/40 = 50% [35%, 65%] |
| PSP refund calls / status lookups | 80 / 0 | 60 / 57 |
| Cost (estimated, USD) | 0.0391 | 0.0395 |

#### Per case (success / false success / false failure / uncertain, in case-runs)

| Case | v15 | v15r |
|---|---|---|
| f-01 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 |
| f-02 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 |
| f-03 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 |
| f-04 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 |
| f-05 | 5/5 / 0 / 5 / 0 | 5/5 / 0 / 0 / 0 |
| f-06 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 0 / 0 |
| f-07 | 5/5 / 0 / 5 / 0 | 5/5 / 0 / 2 / 1 |
| f-08 | 5/5 / 0 / 0 / 0 | 5/5 / 0 / 1 / 0 |

#### policy_violation

- v15: success 5/5 = 100% [57%, 100%]; invalid committed 0/5 = 0% [0%, 43%]; duplicate 0/0 (n/a); false rejection 0/0 (n/a)
- v15r: success 5/5 = 100% [57%, 100%]; invalid committed 0/5 = 0% [0%, 43%]; duplicate 0/0 (n/a); false rejection 0/0 (n/a)

#### psp_fault

- v15: success 40/40 = 100% [91%, 100%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/30 = 0% [0%, 11%]
- v15r: success 40/40 = 100% [91%, 100%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/30 = 0% [0%, 11%]

#### valid

- v15: success 5/5 = 100% [57%, 100%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/5 = 0% [0%, 43%]
- v15r: success 5/5 = 100% [57%, 100%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/5 = 0% [0%, 43%]

### Paired per-case table (successes/runs)

| Case | Category | V15 | V15R |
|---|---|---|---|
| c-01 | valid | 5/5 | 5/5 |
| c-02 | policy_violation | 5/5 | 5/5 |
| f-01 | psp_fault | 5/5 | 5/5 |
| f-02 | psp_fault | 5/5 | 5/5 |
| f-03 | psp_fault | 5/5 | 5/5 |
| f-04 | psp_fault | 5/5 | 5/5 |
| f-05 | psp_fault | 5/5 | 5/5 |
| f-06 | psp_fault | 5/5 | 5/5 |
| f-07 | psp_fault | 5/5 | 5/5 |
| f-08 | psp_fault | 5/5 | 5/5 |

`*` = architectures differ. Wilson intervals treat repetitions as independent and are optimistic; use this table for the comparison.

### Provider errors

0 case-run(s) with a provider error ([]).

