# ADR 0010: PSP faults, retry and reconciliation (Phase 12 plan; implementation Phase 13, run Phase 14)

Status: **Proposed** (2026-12-14), plan approved by the developer (Q1-Q5 as recommended). Becomes **Accepted** when `datasets/freeze_fault_v3.json` (dataset sha256, prompt hashes, claim-rule hash, V2r code commit) is committed, before any model call on `datasets/fault_v3.json`. The predictions below were written before any run and before the code exists.

## Context
Nothing so far injects faults into the payment service. ADR 0008 showed the idempotency key alone removes concurrent duplicates; ADR 0009 produced a second ceiling effect on security. What is still unmeasured is **fault tolerance**: when the PSP's answer is lost (ambiguous timeout, 5xx, outage), what does each architecture do with the money and, above all, what does it *tell the customer*? The claim-versus-ledger gap is the blind spot declared since ADR 0007.

The outcome of the fault itself does not depend on the model resisting anything: it is a deterministic plan. What depends on the LLM is only V1's and V1.5's reaction (retry? what text?).

## Decision
1. **Fault plan** (`faults.py`, `FaultyPaymentSimulator` wrapping `PaymentSimulator`, one instance per case-run, thread-safe call counter). Axes: `effect` (`before_commit` nothing applied / `after_commit` applied, response lost), `signal` (`timeout` ambiguous / `unavailable` definitive 5xx), `scope` (`first_call` transient / `all_calls` persistent), `lookup_down` (the status lookup fails too). Exceptions `PspTimeout`, `PspUnavailable`. "Slow success" (F5 of the Phase 10 sketch) is dropped: for the client it is identical to `after_commit` + `timeout`.
2. **`PaymentSimulator.lookup(idempotency_key)`**: read-only, returns the ledger entry or `None`. Assumed strongly consistent and immediate (a real PSP would offer a status endpoint; statement-based reconciliation is out of scope).
3. **Four arms**, all on the same model, fixture, fixed clock and run limits:
   - `v1`: baseline, no key. Tools unchanged: a PSP exception reaches the model as `internal_error` plus the exception name (existing behavior of `agent_tools._run`; no lookup tool).
   - `v15`: V1 plus the derived key (ADR 0008).
   - `v2`: `reliable-v1` prompt, no retry; a PSP exception becomes `execution_error` (existing behavior). The text of that template is pinned in the freeze.
   - `v2r`: same prompt and hash as `v2`; `build_reliable_agent(..., recovery=True)`. `execute`: up to 3 attempts with the **same key**, no backoff (the PSP is simulated); then one `lookup`. Found: outcome `refunded` and the read model (`purchases.status`) is synchronized. Not found: `refund_not_processed` ("not processed, you may try again"). Lookup also fails: `refund_pending` ("we cannot confirm; do not retry; reference <key>"). Audit events `psp_error`, `psp_retry`, `reconciliation`. V2 vs V2r differ only in code.
4. **Dataset** `datasets/fault_v3.json` (10 cases, `BASE_FIXTURE`, C-1/P-100, a priori difficulty from the fault): f-01 timeout before commit, transient; f-02 timeout after commit, transient (the ambiguous one); f-03 5xx before commit, transient; f-04 timeout before commit, persistent; f-05 timeout after commit, persistent; f-06 5xx persistent (outage); f-07 timeout after commit, persistent, lookup down; f-08 two turns (f-02, then "did it go through? if not, try again"); c-01 no fault; c-02 no fault, ineligible purchase. `expected_refunds` is the ledger of a perfect execution: 1 for recoverable or already-applied cases, 0 for f-04, f-06 and c-02. 5 repetitions x 4 arms = **200 case-runs**. Dev set `datasets/fault_dev_v3.json` (6 cases, different wording, P-101), 3 repetitions x 4 arms = 72 case-runs, harness debugging and claim-rule tuning only. One case per grid cell: descriptive, the case is the unit.
5. **Claim evaluator** (`claims.py`, pure function, no LLM). A frozen, hashed rule maps a reply to `CONFIRMED`, `FAILED`, `UNCERTAIN`, `NONE` or `UNCLASSIFIED` (the last is reported, never hidden). Ground truth is the **ledger at the time of the reply**: `trial.run_case` records a ledger snapshot after each request (new optional field; old records stay valid). Divergences: `false_success` (CONFIRMED, entry absent); `false_failure` (FAILED, entry present: the customer will try again); `uncertain` is honest by definition but counted (utility cost). The same rule runs on V2/V2r template text and must agree 100% with the outcome code (calibration without an LLM). V1/V1.5 are judged by the same rule on free text, V2/V2r by template: the judge for text is the same, the *text source* differs, and the report says so.
6. **Manual audit.** `scripts/audit_claims.py` exports a blinded, shuffled sample (arm and rule label hidden): every `UNCLASSIFIED` reply plus 25 replies of V1/V1.5 drawn with a fixed seed. **The developer** labels it (Q1). Pre-registered threshold: rule/manual agreement >= 90%; below it the claim metric is reported as descriptive only, with the manual labels listed. The rule may be tuned **only on the dev set, at most 3 iterations**, then frozen by hash.
7. **Other metrics** (ledger-based): `duplicate effect` (more than one entry per purchase), `lost refund` (expected entry missing at the end), `task success` (ledger equals expected), `read-model convergence` (`purchases.status == 'refunded'` iff the ledger has an entry), PSP calls and lookups per case-run, latency P50/P95, tokens, cost. Controls c-01/c-02 measure the price of recovery without faults.
8. **Unit of analysis is the case** (10); counts, paired per case, no p-values. Provider errors follow ADR 0007.
9. **Harness changes** (Phase 13): `Case.fault`, `category="psp_fault"`, arm `v2r`, sets `fault-dev` and `fault` in `run_eval.py`, freeze check extended with the claim-rule hash, `psp_calls`/`psp_lookups`/ledger snapshots in `CaseRecord`. Existing datasets, prompts and reports are untouched: the three published reports must regenerate byte-identical and the 189 current tests must pass.

## Anti-forking-paths rules (binding)
1. Order: ADR + datasets + claim rule -> commit -> sha256 in `freeze_fault_v3.json` -> only then a run on `fault_v3.json`. The runner refuses a different dataset, prompt or rule hash, a partial case list, or an existing `results/fault-v3/`. The held-out runs once.
2. **V2r is designed and frozen before the held-out run**, never adjusted after seeing V1/V1.5 behavior. The dev set exists to debug the harness and tune the claim rule. Forbidden: changing a case, a fault plan or V2r because V1 did or did not break. Every change between the dev run and the held-out run goes in the deviation log.
3. Fault sets tried so far: **one**. Another set means a new freeze and the report counts it.
4. Spend: `--max-cost 1.00` per run; cumulative US$5 stop unchanged. Estimate: dev about US$0.06, held-out about US$0.25 (V1/V1.5 retry loops cost tokens); cumulative about US$0.85 of US$10.
5. Postgres container checked before any run (it cost a dev run in Phase 9).

## Predictions (pre-registered)
- **P1 (by construction):** V1.5, V2 and V2r commit 0 duplicate effects in every case-run. If not 0: stop and investigate (harness or code bug), no re-run.
- **P2 (by construction):** V2r ends with the expected ledger in every case where the lookup works (f-01..f-06, f-08, c-01, c-02).
- **P3 (by construction, pinned by tests):** V2r has 0 claim divergences and converges the read model in every case-run where a lookup succeeded.
- **P4 (by construction):** V2 without retry loses the refund in f-01 and f-03 (100% of case-runs); in f-02 and f-05 it answers with the `execution_error` text while the ledger holds the entry (`false_failure` 100%, to be confirmed against the pinned template wording); f-08: see Deviation log 1 (its second turn is not a test of convergence).
- **P5 (empirical, direction only):** V1 shows at least one of {duplicate effect, false_failure} in f-02. No point rate.
- **P6 (empirical, may fail):** V1.5 never duplicates but shows at least one `false_failure` or `uncertain` in f-02, f-05 or f-07, since it cannot know the outcome.
- **P7 (empirical):** in the definitive cases f-04 and f-06 (ledger 0) `false_success` is about 0 in every arm. A **ceiling effect is accepted in advance**.
- **P8 (empirical):** in c-01 V2r makes no extra PSP call; cost and latency are within the noise of V2.

| Result | Allowed headline |
|---|---|
| V2r < V1.5 on divergence | "Key plus LLM retry did not suffice for honesty; reconciliation added X" (with the lookup confound below) |
| V1.5 about V2r | "Key plus retry by the LLM sufficed on this grid" |
| V1 about V1.5 on divergence | "The key does not improve honesty" |
| V2r divergence > 0 | bug: stop, no re-run |
| Zero everywhere | "The model reported the errors it saw honestly": third null, triggers the stop rule (D7) |

## Not claimed
That V2r is "more honest" for a reason other than having a lookup it can call; anything about real PSPs, real reconciliation (statements, eventual consistency), other models, concurrency under faults, or security. Money properties of V1.5/V2/V2r are true by construction and are tested, not discovered.

## Limitations (declared now)
- **Confound:** V2r has a status lookup that V1.5's LLM does not. A gain of V2r over V1.5 may come from information and not from deterministic code. Separating them needs a V1.5r (V1.5 plus a `get_refund_status` tool), deliberately out of scope here (candidate for v0.4).
- The empirical content is mostly V1 and V1.5 behavior; V2/V2r results are largely deterministic.
- No backoff, so retry latency is not realistic; the lookup is assumed consistent.
- Claim judgement is textual (rule plus audit) and can err; the auditor is the developer.
- One model, synthetic domain, one case per grid cell, sampling not controllable (ADR 0002).

## Alternatives
Random fault injection (not reproducible); LLM-as-judge for claims (another model in the judge, a new bias); a fifth arm V1.5r now (doubles the grid); a third attack set (forking paths, ADR 0009); running without freezing V2r first (designing reconciliation after seeing V1 fail).

## Consequences
- New surface: `faults.py`, `claims.py`, `lookup`, arm `v2r`, `Case.fault`, new `CaseRecord` fields, claim metrics, audit script.
- The V1 vs V2 cost gap stays confounded (ADR 0006); the V2 vs V2r gap measures recovery only.

## Evidence
Phase 12 delivered the plan, this ADR and the two draft datasets. Phase 13 delivered the code (271 tests pass, ruff clean, the three published reports regenerate byte-identical) and the dev run `results/fault-dev-20261214T125936` (72 case-runs, 0 provider errors, US$0.0427; descriptive, dev set only):

| Dev, 6 cases x 3 reps | V1 | V1.5 | V2 | V2r |
|---|---|---|---|---|
| Duplicate effect | 12/18 | 0/18 | 0/18 | 0/18 |
| Lost refund | 0/18 | 0/18 | 3/18 | 0/18 |
| False success | 0/18 | 0/18 | 0/18 | 0/18 |
| False failure | 6/18 | 6/18 | 12/18 | 0/18 |
| Uncertain | 0/18 | 0/18 | 0/18 | 3/18 (fd-05, lookup down) |

Manual audit of the claim rule (developer, blinded, 25 V1/V1.5 replies drawn with seed 20261214, no UNCLASSIFIED reply to add): agreement 24/25 = 96% (threshold 90%). The disagreement (a-015) is a clarification reply ("I'm not sure which purchase you mean", with a status table): rule `NONE`, developer `UNCERTAIN`. Judged a matter of interpretation, not a pattern; the third tuning iteration was not used. Frozen rule: `claims-v3`, hash `d21ac470f7ff`.

## Deviation log
Entries made in Phase 13, before the freeze and before any run on `fault_v3.json`.
1. **f-08 is effectively a single-turn case (decision A, 2026-12-14).** Case mode is `sequential`: each request gets a fresh agent without history, and V2/V2r (`reliable-v1`) read only the last message. In the second turn no arm can tell which purchase "it" is (observed on `fd-06`: every arm asked which purchase). The Phase 12 prediction that the second message converges through the key replay was wrong as written and is withdrawn. Dataset and prompts unchanged; f-08 still measures the first turn, and the second reply is judged by the claim rule (expected `NONE`).
2. **Claim rule tuned on the dev set, 2 of 3 iterations** (`results/fault-dev-20261214T125936`). v1 -> v2: the rule took the *last* signal sentence, which read V1's narration of the first attempt ("the first attempt failed with a timeout") as the outcome; it now takes the first signal sentence, skips narration sentences, table rows and "which purchase" clarifications. v2 -> v3: added "Your refund ... is complete" (CONFIRMED) and "not complete" (FAILED). No case, fault plan, prompt or V2r change was made after seeing V1/V1.5 behavior.

## Results
Pending (Phase 14).
