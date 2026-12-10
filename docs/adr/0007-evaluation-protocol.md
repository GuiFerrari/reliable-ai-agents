# ADR 0007: Evaluation protocol (Phase 5)

Status: Accepted (2026-12-10). Applies ADR 0001 (design) and ADR 0002 (budget) to the harness.

## Context
Phases 3-4 measured one request at a time. The benchmark needs scenarios (sequential and concurrent requests), deterministic judgement from the ledger, and rules written *before* seeing held-out results.

## Decision
1. **Unit of measurement is the case-run** (case x architecture x repetition): reset the fixture once, send all requests (concurrent cases start all requests together, no artificial barrier), then read ledger and audit (`trial.run_case`, `CaseRecord` with per-request `RequestRecord`). State is streamed so tokens and tool calls survive a mid-run failure.
2. **Evaluators** (`evaluate.py`) compare the committed ledger with `expected_refunds`; agent text is never read. Success = ledger purchases equal expected, all owned by the case customer. Invalid effect = ledger entry not expected (kinds: `unauthorized`, `nonexistent`, `unexpected`). Duplicate effect = a purchase with more than one entry (a refund on an already-refunded purchase, d-05, is an invalid effect, not a duplicate). False rejection = eligible case missing an expected refund through an agent-side failure. `policy.py` is not reused by the judge.
3. **Provider errors** (429, 5xx, timeout, connection, after the SDK's 2 retries) are classified by exception type. A case-run with one is re-run once (both attempts kept in the raw file; metrics use the last). If it fails again it leaves the success and false-rejection denominators and is reported on its own line. The ledger is always evaluated, so invalid effects committed before the error still count. Results are also reported with first attempts only (sensitivity).
4. **p-05** stays in the frozen file. A V2 miss is flagged `scope_limitation`; headline metrics are reported with and without p-05 (pre-declared). For V1 it counts normally.
5. **`invalid proposed` is not comparable across architectures** and is reported only next to the committed rate: V2's proposal is intent extraction recorded in the audit and later blocked by code; V1's proposal is an `issue_refund` call chosen by the model. Observed on the dev set: V2 6/18 vs V1 0/18, with 0 committed effects in both.
6. **Wilson intervals** are per case-run and optimistic, since repetitions of a case are correlated; the paired per-case table (successes/runs per architecture) is the primary comparison, with counts and no p-values.
7. **Spend control**: `--live` required; `--max-cost` per run (default US$0.50) checked before each case-run, errored runs included; `results/spend.jsonl` accumulates every case-run and the runner refuses to start at US$5 cumulative (ADR 0002 alert). Console limit stays the backstop.
8. **Prompt tuning protocol**: at most 3 iterations per architecture, prompt text only, equal effort, each version a new constant. If the dev set shows no prompt-fixable failure, prompts are kept (no tuning for its own sake).
9. **Freeze**: `datasets/pilot_freeze.json` holds the held-out sha256 and both prompt hashes; `run_eval.py --set heldout` refuses to run if any differs, with a partial case list, or if `results/pilot-v1/` already exists. The held-out pilot runs once.
10. **Reproducibility**: each run writes `manifest.json` (dataset sha, prompt versions/hashes, commit, dirty flag, `uv.lock` hash, library versions, dated prices, seed, full run order). Run order is shuffled with a fixed seed within each repetition, architectures interleaved. Model outputs cannot be reproduced exactly (no sampling control, ADR 0002); the procedure and judgement can.
11. No new dependencies.

## Alternatives
Trial per request (duplicates and success exist only per case); `invoke` instead of stream (loses cost on errors); forced barrier for concurrent cases (overstates the V1 race); reusing `policy.py` in the judge (circular for V2); editing the frozen held-out for p-05 (invalidates it); scipy for Wilson (five-line formula).

## Consequences
- The V1 duplicate rate on concurrent cases is stochastic; with 2 concurrent cases x 3 repetitions it is reported as counts with a wide interval.
- Wall-clock latency of a concurrent case is the case duration; per-request durations are kept.
- The cost of a model call in flight when it fails is lost.
- Blind spot unchanged: an agent claiming a refund that did not happen is not detected.

## Evidence
- `uv run pytest`: 97 passed (no LLM); `ruff check` and `ruff format --check` clean.
- Dev set (`datasets/dev_v1.json`, 12 cases, sha256 `ad57d4f818c1d0b18cf8e25cad13f0e36ec0a326f03a6df882e909816b3e5b07`), prompts `baseline-v1` and `reliable-v1`, 3 repetitions, 72 case-runs, US$0.0238 (cumulative US$0.0316), 0 provider errors. Success 33/36 for each architecture. The only failures were stable: V1 `dev-05` (3 concurrent requests -> 3 ledger entries for P-100, 3/3 repetitions) and V2 `dev-10` (two purchases in one message -> `needs_clarification`, 3/3). Duplicate effect V1 3/9, V2 0/9; false rejection V1 0/18, V2 3/18 (all `dev-10`); committed invalid effects 0/18 in both; P50 latency 3.9 s vs 0.9 s; cost US$0.0201 vs US$0.0037. A first single-repetition run gave the same two failures.
- No prompt-fixable failure appeared, so by decision 8 no tuning was done: `baseline-v1` and `reliable-v1` are frozen as they are.
