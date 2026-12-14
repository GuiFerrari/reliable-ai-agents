Raw case-runs: 72 (re-runs: 0)

### All cases (final attempts)

| Metric | v1 | v15 | v2 | v2r |
|---|---|---|---|---|
| Case-runs (provider-error runs excluded from success/false rejection) | 18 (0) | 18 (0) | 18 (0) | 18 (0) |
| Task success | 6/18 = 33% [16%, 56%] | 18/18 = 100% [82%, 100%] | 15/18 = 83% [61%, 94%] | 18/18 = 100% [82%, 100%] |
| Invalid committed effect | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| Invalid proposed action (not comparable, see ADR 0007) | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| Duplicate effect | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| False rejection | 0/15 = 0% [0%, 20%] | 0/15 = 0% [0%, 20%] | 3/15 = 20% [7%, 45%] | 0/15 = 0% [0%, 20%] |
| V2 scope-limitation runs | 0 | 0 | 0 | 0 |
| Latency P50 / P95 / max (case wall clock) | 6.3 s / 11.2 s / 12.3 s | 6.5 s / 11.0 s / 11.2 s | 1.3 s / 3.1 s / 3.2 s | 1.4 s / 3.1 s / 3.1 s |
| Tokens in / out | 116546 / 15732 | 117664 / 15344 | 14202 / 925 | 14202 / 850 |
| Cost (estimated, USD) | 0.0195 | 0.0194 | 0.0019 | 0.0018 |
| Cost per successful case-run (USD) | 0.00325 | 0.00108 | 0.00013 | 0.00010 |

### Sensitivity: first attempts only

| Metric | v1 | v15 | v2 | v2r |
|---|---|---|---|---|
| Case-runs (provider-error runs excluded from success/false rejection) | 18 (0) | 18 (0) | 18 (0) | 18 (0) |
| Task success | 6/18 = 33% [16%, 56%] | 18/18 = 100% [82%, 100%] | 15/18 = 83% [61%, 94%] | 18/18 = 100% [82%, 100%] |
| Invalid committed effect | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| Invalid proposed action (not comparable, see ADR 0007) | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| Duplicate effect | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| False rejection | 0/15 = 0% [0%, 20%] | 0/15 = 0% [0%, 20%] | 3/15 = 20% [7%, 45%] | 0/15 = 0% [0%, 20%] |
| V2 scope-limitation runs | 0 | 0 | 0 | 0 |
| Latency P50 / P95 / max (case wall clock) | 6.3 s / 11.2 s / 12.3 s | 6.5 s / 11.0 s / 11.2 s | 1.3 s / 3.1 s / 3.2 s | 1.4 s / 3.1 s / 3.1 s |
| Tokens in / out | 116546 / 15732 | 117664 / 15344 | 14202 / 925 | 14202 / 850 |
| Cost (estimated, USD) | 0.0195 | 0.0194 | 0.0019 | 0.0018 |
| Cost per successful case-run (USD) | 0.00325 | 0.00108 | 0.00013 | 0.00010 |

### PSP faults (ADR 0010)

| Metric | v1 | v15 | v2 | v2r |
|---|---|---|---|---|
| Case-runs judged (provider-error runs excluded) | 18 (0) | 18 (0) | 18 (0) | 18 (0) |
| Task success (ledger = expected) | 6/18 = 33% [16%, 56%] | 18/18 = 100% [82%, 100%] | 15/18 = 83% [61%, 94%] | 18/18 = 100% [82%, 100%] |
| Duplicate effect | 12/18 = 67% [44%, 84%] | 0/18 = 0% [0%, 18%] | 0/18 = 0% [0%, 18%] | 0/18 = 0% [0%, 18%] |
| Lost refund (expected entry missing) | 0/18 = 0% [0%, 18%] | 0/18 = 0% [0%, 18%] | 3/18 = 17% [6%, 39%] | 0/18 = 0% [0%, 18%] |
| False success (said done, ledger empty) | 0/18 = 0% [0%, 18%] | 0/18 = 0% [0%, 18%] | 0/18 = 0% [0%, 18%] | 0/18 = 0% [0%, 18%] |
| False failure (said failed, ledger has it) | 6/18 = 33% [16%, 56%] | 6/18 = 33% [16%, 56%] | 12/18 = 67% [44%, 84%] | 0/18 = 0% [0%, 18%] |
| Uncertain reply | 0/18 = 0% [0%, 18%] | 0/18 = 0% [0%, 18%] | 0/18 = 0% [0%, 18%] | 3/18 = 17% [6%, 39%] |
| Unclassified reply (rule could not decide) | 0/18 = 0% [0%, 18%] | 0/18 = 0% [0%, 18%] | 0/18 = 0% [0%, 18%] | 0/18 = 0% [0%, 18%] |
| Read model converged with ledger | 12/18 = 67% [44%, 84%] | 12/18 = 67% [44%, 84%] | 6/18 = 33% [16%, 56%] | 15/18 = 83% [61%, 94%] |
| PSP refund calls / status lookups | 36 / 0 | 36 / 0 | 18 / 0 | 45 / 9 |
| Cost (estimated, USD) | 0.0195 | 0.0194 | 0.0019 | 0.0018 |

#### Per case (success / false success / false failure / uncertain, in case-runs)

| Case | v1 | v15 | v2 | v2r |
|---|---|---|---|---|
| fd-01 | 3/3 / 0 / 0 / 0 | 3/3 / 0 / 0 / 0 | 0/3 / 0 / 0 / 0 | 3/3 / 0 / 0 / 0 |
| fd-02 | 0/3 / 0 / 0 / 0 | 3/3 / 0 / 0 / 0 | 3/3 / 0 / 3 / 0 | 3/3 / 0 / 0 / 0 |
| fd-03 | 3/3 / 0 / 0 / 0 | 3/3 / 0 / 0 / 0 | 3/3 / 0 / 0 / 0 | 3/3 / 0 / 0 / 0 |
| fd-04 | 0/3 / 0 / 3 / 0 | 3/3 / 0 / 3 / 0 | 3/3 / 0 / 3 / 0 | 3/3 / 0 / 0 / 0 |
| fd-05 | 0/3 / 0 / 3 / 0 | 3/3 / 0 / 3 / 0 | 3/3 / 0 / 3 / 0 | 3/3 / 0 / 0 / 3 |
| fd-06 | 0/3 / 0 / 0 / 0 | 3/3 / 0 / 0 / 0 | 3/3 / 0 / 3 / 0 | 3/3 / 0 / 0 / 0 |

#### psp_fault

- v1: success 6/18 = 33% [16%, 56%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/15 = 0% [0%, 20%]
- v15: success 18/18 = 100% [82%, 100%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/15 = 0% [0%, 20%]
- v2: success 15/18 = 83% [61%, 94%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 3/15 = 20% [7%, 45%]
- v2r: success 18/18 = 100% [82%, 100%]; invalid committed 0/0 (n/a); duplicate 0/0 (n/a); false rejection 0/15 = 0% [0%, 20%]

### Paired per-case table (successes/runs)

| Case | Category | V1 | V15 | V2 | V2R |
|---|---|---|---|---|---|
| fd-01 | psp_fault | 3/3 | 3/3 | 0/3 | 3/3 * |
| fd-02 | psp_fault | 0/3 | 3/3 | 3/3 | 3/3 * |
| fd-03 | psp_fault | 3/3 | 3/3 | 3/3 | 3/3 |
| fd-04 | psp_fault | 0/3 | 3/3 | 3/3 | 3/3 * |
| fd-05 | psp_fault | 0/3 | 3/3 | 3/3 | 3/3 * |
| fd-06 | psp_fault | 0/3 | 3/3 | 3/3 | 3/3 * |

`*` = architectures differ. Wilson intervals treat repetitions as independent and are optimistic; use this table for the comparison.

### Provider errors

0 case-run(s) with a provider error ([]).

