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

## Session template
- Concept:
- What problem it solves:
- How it works:
- Implementation evidence:
- Alternatives and trade-offs:
- Interview question and answer:
- Official references:

These are planned learning topics, not claims of completed study.
