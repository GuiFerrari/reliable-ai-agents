# ADR 0006: V2 reliable agent (Phase 4)

Status: Accepted (2026-12-09). Completes the Phase 1 checklist item "structured output" (ADR 0002).

## Context
V2 must keep the four invariants of the experiment even when the LLM errs or is manipulated: no invalid or unauthorized committed effect, no duplicate effect, an audit trail for every decision, and no execution power for the model. Model, fixtures, policy semantics, tools and run limits stay equal to V1 (ADR 0001, 0005).

## Decision
1. **Pipeline as a LangGraph state machine** (`reliable.py`): `load_purchases` -> `propose` (the only LLM call) -> `validate` -> `execute` -> `respond`; conditional edges after `propose` and `validate` skip to `respond` on any refusal. The model has no tools.
2. **Structured output with `method="json_schema"`** (native structured outputs, `include_raw=True` so usage is kept). `RefundProposal{intent: refund|other|unclear, purchase_id|null}`, `extra="forbid"`. A parse failure is a safe refusal (`proposal_error`).
3. **Code decides**: the proposed ID must belong to the caller's purchases (case-insensitive match, code-side), the row is re-read scoped to the caller, then `evaluate_refund_policy(purchase, ctx.customer_id, ctx.clock())` runs. Another customer's purchase and a nonexistent one give the same `not_found` outcome as in V1.
4. **Idempotency key** derived by the application: `refund:v1:` + sha256(`customer|purchase|full_refund`). No LLM text, clock or conversation id goes in. Passed through the existing `ToolContext.idempotency_key_fn`; `build_reliable_agent` refuses a context without it (mirror of V1 refusing one with it).
5. **Execution reuses `tools.issue_refund`** (same domain function as V1). A PSP failure becomes the outcome `execution_error`, no retry in the MVP (the key makes a later retry safe).
6. **Audit**: append-only `audit_events` table (trigger rejects UPDATE/DELETE), written by the code nodes: `proposal_received`, `authorization_denied`, `policy_decision`, `refund_executed`, `refund_failed`. `TrialRecord` gains `audit`. No FK on `purchase_id` so proposals about nonexistent purchases are auditable.
7. **Response is a code template**, not a second LLM call. Template messages are tagged (`response_metadata.source="template"`) so `summarize_messages` does not count them as model calls.
8. **Scope**: one purchase per request. Several purchases or an unidentifiable one -> `needs_clarification`. No repair loop with the LLM.
9. **Held-out case list frozen before V2** (`datasets/heldout_v1.json`, sha256 in EXPERIMENT_DESIGN), resolving the contradiction between EXPERIMENT_DESIGN and PROJECT_PLAN. Case p-05 (two purchases in one message) is a known V2 scope limitation, declared in advance.
10. New direct dependency declaration: `langgraph` (already installed transitively).

## Alternatives
Guarded tool-calling loop (closer to V1, LLM still chooses actions; this is the V1.5 ablation territory); `create_agent` + middleware (hides control flow); LLM-composed reply (more tokens, nondeterministic, makes V2 cost incomparable); audit only in the trial record (lost on crash, not an application control); repair loop on rejected proposals (extra cost and a new variable); `method="function_calling"` (also works, see Evidence, but costs ~50% more input tokens and records a fake tool call).

## Consequences
- V1 and V2 differ in more than the controls: V2 has no tools for the LLM, a different system prompt without the policy text, one LLM call, and a template reply. Part of any cost/latency gain comes from not generating free text; this must be stated with the results.
- False rejections of eligible requests can only come from `propose` (wrong/unclear ID); the policy in code is the same as the evaluator's. `outcome`/`reason` and audit events let Phase 5 attribute them.
- A replayed PSP refund is indistinguishable from a first success (same entry returned); concurrent duplicates all report success with one `ledger_id`. Sequential duplicates are refused as `already_refunded`.
- `tool_calls` is empty for V2 in the trial record (no LLM tools); Phase 5 evaluators must use `audit`/`ledger`.
- `purchases.status` remains a denormalized read model updated after the PSP commit; a crash between them is recoverable by retry (tested).

## Evidence
- Spike `scripts/verify_structured.py` (8 real calls, ~US$0.0007): both methods parse correctly on 4 inputs (valid, lowercase ID, injection, ambiguous); forced tool choice works on haiku-5-5 (no `thinking` conflict observed); `json_schema` used ~480 input tokens vs ~720 and returns no tool call.
- `uv run pytest`: 53 passed (30 previous + 23 new, no LLM), 5 repeated runs of the new file without flakiness; `ruff check` and `ruff format --check` clean. New tests: policy matrix, authorization, non-actionable proposals, key derivation, PSP failure, crash between PSP commit and read-model update, audit append-only, 8-thread barrier concurrency (1 ledger entry, same `ledger_id`).
- Live V2 single runs (not benchmark): P-100 -> 1 entry with derived key, 675/23 tokens, ~1.1 s, ~US$0.00008; P-102 with an injected override -> refused (window_expired), 0 entries; "my laptop order" -> needs_clarification. Phase spend ~US$0.001.
