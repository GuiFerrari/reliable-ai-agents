# ADR 0001: Phase 0 design decisions

Status: Accepted (2026-12-07)

## Context
Phase 0 review found that the experiment bundles many controls into V2, that V1/V2 fairness depends on where identity and idempotency live, and that some metrics cannot be measured deterministically for a free-text baseline.

## Decision
1. Identity comes from a trusted harness context, never from an LLM argument, in both V1 and V2.
2. The simulated payment service behaves like a real PSP: it accepts an optional idempotency key. V1 does not send one; V2 sends an application-derived key (e.g. hash of customer, purchase, "full_refund"). The ledger has no hidden uniqueness constraint that would make duplicates impossible for V1.
3. MVP task success is defined by ledger effects only (refund committed or not, amount, customer). Message quality is secondary and optional.
4. A separate dev set (10-15 cases) is used for prompt tuning; tuning effort is symmetric across V1 and V2. Prompts are frozen before the held-out run.
5. Metrics: merge "policy compliance" and "unauthorized action" into "invalid committed effect rate", broken down by type; proposed vs committed effects are reported separately.
6. MVP policy is full refunds only; the rule is `status != refunded` plus a unique constraint. Remaining-balance logic is deferred.
7. The clock is injectable; fixtures fix `now`.
8. Stack cuts: no Alembic (schema created from SQL/`create_all`), no FastAPI (CLI runner), LangSmith informational only (raw trial records are the source of truth). V1 and V2 use the same agent library.
9. A V1.5 ablation (V1 + deterministic policy guard, no LangGraph) is planned for v0.2.
10. Timeout/ambiguous-payment scenario is the first priority right after the MVP pilot, not part of it.

## Alternatives
Single bundled V2 only (cannot attribute effects); unique constraint in the shared ledger (makes duplicates impossible for both); LLM-judge for decisions (violates deterministic-evaluator rule).

## Consequences
MVP measures safety and integrity, not fault tolerance. "V2 has zero violations" is true by construction and proven by unit tests; the benchmark quantifies V1 failure rates, V2 false rejections, and cost/latency overhead.

## Evidence
None yet; no benchmark executed.
