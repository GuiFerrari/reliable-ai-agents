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

## Session template
- Concept:
- What problem it solves:
- How it works:
- Implementation evidence:
- Alternatives and trade-offs:
- Interview question and answer:
- Official references:

These are planned learning topics, not claims of completed study.
