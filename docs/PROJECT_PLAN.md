# Project Plan

Status: approved 2026-12-07 (see ADR 0001). Original brief kept locally, not published.

## MVP policy
- Only the authenticated owner can access a purchase; identity comes from a trusted harness context.
- Purchases must be completed, flagged `eligible`, and within 30 days of purchase (inclusive, UTC, injectable fixed `now`).
- Amounts are positive integers in minor currency units.
- Full refunds only; rule is `status != refunded` plus a unique constraint. Partial refunds, remaining balance, amount limits and human approval are deferred.
- Repeated requests for the same full refund must not create additional financial effects.
- The simulated payment ledger (PSP-like, optional idempotency key) is the source of truth.

## Scope note
The MVP measures safety and integrity controls, not fault tolerance (timeouts, retries, reconciliation are v0.2).

## Roadmap
| Phase | Deliverable | Acceptance criterion | Est. hours |
|---|---|---|---:|
| 0 Planning | Approved policy and design | Done | 2-3 |
| 1 Setup | Python, uv, Postgres (Docker), CI skeleton, git init, model/pricing verification | Tests and lint run; model pinned | 3-5 |
| 2 Domain | Fixtures, tools, PSP-like ledger, injectable clock | Policy and tool tests pass (done, ADR 0004) | 6-9 |
| 3 Baseline | V1 tool-calling agent | Valid refund works end to end (done, ADR 0005) | 4-6 |
| 4 Reliable | Held-out case list frozen (step 0), then V2 LangGraph, validation, idempotency, audit | Policy and concurrency tests pass (done, ADR 0006) | 8-12 |
| 5 Evaluation | Dev set, multi-request runner, evaluators, raw results (held-out list frozen in Phase 4) | Reproducible pilot, both versions (done, ADR 0007) | 8-12 |
| 6 Publication | README, diagrams, charts, post | Claims traceable to evidence (done, `docs/CLAIMS.md`) | 4-6 |

Working estimate: 40-60 hours (original 18-27 judged optimistic). API budget: hard cap US$10, alert US$5 (ADR 0002). Model: Claude Haiku 5.5, pending Phase 1 verification.

## Later releases
v0.2 (done): V1.5 ablation (ADR 0008) and hard attacks (ADR 0009). v0.3 (planned, Phase 10 in `docs/study/phase-10-v03-planning.md`): ambiguous PSP timeout, retry and reconciliation with deterministic fault plans (Phase 12 = detailed plan and ADR 0010, done as Proposed; Phase 13 implementation and dev run done, freeze done; Phase 14 run: done, ADR 0010 Results), then (Phase 15, ADR 0011, done) a V1.5r arm to split lookup from code; the second model was dropped by the stop rule, then a weaker model to test the ceiling. Stop rule: if both give a null or ceiling result, consolidate and publish, with no fourth attack round. Triggered by ADR 0011: Phase 16 consolidates and publishes as `v0.3`. Not planned now: human approval, checkpoints, LangSmith. v1.0: RAG, model comparisons, demo.

## LinkedIn commitment
Three posts: the experiment; idempotency in agents; what controls cost and do not solve. Other ideas stay in the idea bank.

## Definition of done
Both architectures run against equivalent fixtures; tests pass; configuration and raw outcomes preserved; limitations documented; README has reproduction commands; claims match evidence.
