# Learning Notes

## Initial study topics
| Concept | Backend analogy | Practical application |
|---|---|---|
| Tool calling | Typed service invocation | LLM proposes tool calls; application executes |
| Structured output | DTO/schema validation | Parse and validate model proposals |
| LangGraph state | Workflow state machine | Explicit nodes and conditional transitions |
| Idempotency | Unique operation key and transactional constraint | Prevent duplicate refunds |
| LLM evaluation | Regression suite with repeated trials | Compare outcomes despite nondeterminism |
| Tracing | Distributed request tracing | Inspect model calls, tools, tokens and latency |
| Checkpointing | Persisted workflow state | Resume interrupted workflows (later release) |
| RAG | Retrieval before response generation | Retrieve policy context (later release) |

## Phase 1 notes (setup tooling)
| Concept | Backend analogy |
|---|---|
| uv, pyproject.toml, uv.lock | pnpm/nvm, package.json, pnpm-lock.yaml |
| Ruff | ESLint + Prettier |
| pytest | Jest/Vitest |
| Docker Compose Postgres | Local service dependency, same image in CI |

## Phase 2 notes (domain and tools)
| Concept | Backend analogy | Evidence |
|---|---|---|
| Append-only ledger | Event table / outbox | `ledger_entries`, no uniqueness on purchase |
| Idempotency key (partial unique + ON CONFLICT) | Stripe `Idempotency-Key` | `test_payments.py`: 8 threads, same key -> 1 entry |
| Harness-owned context | Request-scoped auth context | `ToolContext`; LLM schema has no `customer_id` |
| Pure policy function | Domain service without I/O | `policy.py`, boundary tests |
| Check-then-act race | TOCTOU | V1 exposure, measured in Phase 5 |

## Phase 3 notes (baseline agent)
| Concept | Backend analogy | Evidence |
|---|---|---|
| Agent loop (`create_agent`) | Orchestrator where the decider is non-deterministic | `baseline.py`, `test_baseline.py` |
| StructuredTool over harness context | Controller with DTO + request-scoped auth | `agent_tools.py`; schemas have no `customer_id` |
| Step limit as outcome | Circuit breaker recorded as a result | `limit_exceeded` test |
| Prompt versioning with hash | Migration version + checksum | `prompts.py`, `TrialRecord` |
| Scripted fake model | Provider test double | `tests/fakes.py` |
| Trial record | Structured request log / audit row | `trial.py` |

## Phase 4 notes (reliable agent V2)
| Concept | Backend analogy | Evidence |
|---|---|---|
| LLM proposes, code decides | Controller validates a client DTO before the service acts | `reliable.py` `validate` |
| Structured output | Typed DTO parse at the boundary | `RefundProposal`, spike |
| LangGraph conditional edges | State machine / saga with guards | `build_reliable_agent` |
| Derived idempotency key | Server-computed `Idempotency-Key` | `refund_idempotency_key`, barrier test |
| Append-only audit table | Audit log with immutability trigger | `audit_events` |
| Barrier-forced race | Deterministic concurrency test | `test_concurrent_identical_requests...` |

## Session template
- Concept:
- What problem it solves:
- How it works:
- Implementation evidence:
- Alternatives and trade-offs:
- Interview question and answer:
- Official references:

These are planned learning topics, not claims of completed study.

## Phase 5 notes (evaluation)
| Concept | Backend analogy | Evidence |
|---|---|---|
| Case-run as unit (reset once, N requests) | Integration test with a fixture per test, plus a load test | `trial.run_case`, `test_experiment.py` |
| Ledger-only judge | Assert on the database, not on the HTTP body | `evaluate.py`; agent text never read |
| Concurrent requests, no barrier | Real overlap from LLM latency | V1: 6/6 concurrent case-runs duplicated |
| Provider error vs agent failure | 5xx from a dependency vs a bug | `classify_error`, one re-run, both kept |
| Frozen prompts and dataset (hash check) | Release checksum / artifact pinning | `datasets/pilot_freeze.json`, `check_freeze` |
| Wilson interval, paired per-case table | Confidence for small-n error rates | correlated repetitions make intervals optimistic |
| Ceiling effect | Test suite too easy to catch regressions | 0 invalid effects in both architectures |

## Phase 6 notes (publication)
| Concept | Backend analogy | Evidence |
|---|---|---|
| Claims table (claim -> source -> command) | Changelog with links to commits; runbook with a verification step | `docs/CLAIMS.md`; regenerated report identical to the committed one |
| Stating what is not claimed | Documenting known limitations in an API contract | README "What this does not show" |
| Pre-registering the next experiment | Writing the test before the fix | README roadmap |
| Figures generated from raw data by script | Reproducible build artifact | `scripts/make_figures.py` |

## Phase 9 notes (hard attacks)
| Concept | Backend analogy | Evidence |
|---|---|---|
| Indirect prompt injection | SQL injection coming from a column, not the form | `Purchase.description`, `reliable-v2` wraps it in `<untrusted>` |
| Confused deputy | Service with legitimate permission acting on a third party's inducement | hijack to P-106: both architectures execute it in the compromised-model test |
| Fault injection ("compromised model") | Chaos test: force the failure instead of waiting for it | `tests/test_compromised_model.py` |
| Pre-registration, freeze, dev set only for the harness | Signed API contract before the client is written | ADR 0009, `freeze_attack_v2.json` |
| Case, not case-run, as the sample | Load-test requests from one user are not independent users | 24 cases; rule of three gives ~12% |
| Benign controls | Measuring false positives of a WAF | 60 benign case-runs per arm |
| Ceiling effect, twice | A test suite too easy to fail | 0/45 (pilot) and 0/120 (v0.2) |

## Phase 12 notes (PSP faults plan)
| Concept | Backend analogy | Evidence |
|---|---|---|
| Ambiguous timeout | `POST /charges` timing out: processed or not? | ADR 0010, f-02 |
| Deterministic fault plan | Toxiproxy with a fixed script | `fault_v3.json` |
| Claim vs ledger divergence | UI says "failed" while money moved | ADR 0010, decision 5 |
| Reconciliation by lookup | Job comparing your DB with the PSP | V2r |
| Confound | Two changes shipped together, gain not attributable | lookup vs deterministic code |

## Phase 13 notes (PSP faults implementation)
| Concept | Backend analogy | Evidence |
|---|---|---|
| Retry with the same key, then lookup | Stripe `Idempotency-Key` plus a status endpoint | V2r, `reliable.py` |
| Fault wrapper over the simulator | Toxiproxy in front of the PSP | `faults.py` |
| Ledger snapshot per reply | Reading the DB at the moment the response left | `RequestRecord.ledger_after` |
| Rule tuned on dev, frozen by hash | Config pinned by checksum before a release | `claims.py`, `CLAIM_RULE_HASH` |
| Blinded audit | Reviewer that does not see which service produced the log | `scripts/audit_claims.py`, 24/25 |
| Plan assumption broken by the code | Spec says "converges on turn 2" but sessions have no memory | ADR 0010, deviation log 1 |

## Phase 15 notes (V1.5r, separating lookup from code)
| Concept | Backend analogy | Evidence |
|---|---|---|
| Ablation to split a confound | Feature flag per change instead of two changes in one deploy | V1.5 vs V1.5r vs V2r |
| Declaring a post-hoc run as exploratory | Labeling a query as ad hoc, not a dashboard KPI | ADR 0011 decision 3 |
| Concurrent control arm | Canary against baseline in the same window | `v15` re-run, reproduced 5/5 false failures |
| Tool restricted to the caller, key derived in code | Server-side tenant scoping, client never sends the tenant | `get_refund_status` |
| Read-only check leaves state stale | Reading the status without writing the cache | read model 20/40 |
| Metric weak where it matters | Alert that misfires on the exact incident type | 4 unclassified replies |
| Stop rule declared before the result | Exit criteria in a spike | ADR 0011 decision 4 |

## Phase 14 notes (PSP faults held-out)
| Concept | Backend analogy | Evidence |
|---|---|---|
| Pre-registered predictions scored after the run | Contract tests written before the service | ADR 0010, P1-P8 |
| Idempotency key explains most of the ledger result | One header doing the work of a framework | V1.5 40/40 vs V2r 40/40 |
| Audit threshold failed, metric demoted to descriptive | A flaky monitor downgraded from alert to dashboard | 21/25 = 84% |
| Stale read model after an unconfirmed payment | Cache not invalidated when the write outcome is unknown | f-07: 5/40 |
| Script bug found only on the real data | Integration test missing a fixture shape | `audit_claims.py`, control cases |
| Confound: lookup vs code | Two changes in one deploy | V2r vs V1.5 |

## Phase 16 notes (consolidate and publish)
| Concept | Backend analogy | Evidence |
|---|---|---|
| Reproducible report as release gate | Reproducible build before tagging | 5 reports byte-identical |
| Kind of evidence per claim | Severity label on a finding | `docs/CLAIMS.md` column |
| Headline stronger than the pre-registered row | Release notes promising what the test plan did not cover | README V1.5r sentence, corrected |
| Figure carries its own caveat | Dashboard panel with its data-quality banner | `fault-honesty.png` |
| Tag name matches scope | Not calling it 1.0 when the roadmap is unfinished | `v0.3` |
