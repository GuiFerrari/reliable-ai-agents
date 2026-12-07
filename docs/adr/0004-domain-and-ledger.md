# ADR 0004: Domain, ledger and tool design (Phase 2)

Status: Accepted (2026-12-07). Amends ADR 0003 (SQLAlchemy is not adopted).

## Context
V1 and V2 need a shared, deterministic domain. The ledger must allow duplicate effects for callers that send no idempotency key (otherwise V1 is not vulnerable and the experiment measures nothing), without sabotaging V1.

## Decision
1. **Ledger**: append-only `ledger_entries`; no uniqueness on `purchase_id`. A partial unique index on `idempotency_key WHERE NOT NULL` models a PSP. The simulator inserts with `ON CONFLICT ... DO NOTHING RETURNING` and replays the original entry on conflict.
2. **PSP is an external system**: own connection, own commit. `purchases.status = 'refunded'` is a denormalized read model updated after the PSP commit; the ledger is the source of truth.
3. **Policy** is a pure function (`policy.py`). V1 receives it only as prompt text; V2 and evaluators execute it. Tools enforce authorization (ownership) but not policy (D1, option A).
4. **Identity, clock and idempotency key come from `ToolContext`** (harness-owned). The LLM-visible Pydantic schemas contain business arguments only. Another customer's purchase returns the same `not_found` as a nonexistent one.
5. **Fixture reset**: `TRUNCATE ... RESTART IDENTITY CASCADE` + seed. Tests use a dedicated `reliable_test` database.
6. **psycopg 3 directly, no SQLAlchemy.** Three tables, few queries; explicit SQL keeps `ON CONFLICT` and transaction boundaries visible. Deviates from the stack listed in CLAUDE.md and ADR 0003.
7. **New dependency**: `pydantic`.
8. **Fault-injection seam**: the PSP is injected through the context as a concrete class; no `Protocol` until a second implementation exists. Fault wrappers are v0.2.

## Alternatives
Unique constraint on `purchase_id` (makes duplicates impossible for both versions); policy check inside the refund tool (hides V1/V2 contrast, leaks business rules into the capability layer); template database per trial (only worthwhile for parallel trials); SQLAlchemy ORM/Core; in-memory PSP mock (does not prove real concurrency).

## Consequences
- The V1 check-then-act race at tool level is not deterministic, so it is measured in the benchmark, not asserted in unit tests. The PSP-level test proves the ledger permits duplicates.
- A sequential duplicate in V1 is prevented only if the LLM reads `status = refunded` and follows the prompt.
- No SQLAlchemy means a later move to it would be a rewrite of `db.py`, `payments.py`, `tools.py` (small).

## Evidence
`uv run pytest`: 21 passed (policy boundaries, reset, PSP concurrency with 8 threads: no key -> 8 entries, same key -> 1 entry, tools authorization and concurrent keyed refunds -> 1 entry), repeated 5 times with no flakiness. `ruff check` and `ruff format --check` clean. CI not yet run (no remote). No LLM calls, no benchmark.
