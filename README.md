# Building Reliable AI Agents

> Building AI applications is easy. Building reliable AI applications is engineering.

An experiment comparing a **baseline tool-calling agent (V1)** with **reliability-focused agents (V2 and variants)** on a synthetic refund service. The question: how much do ordinary software-engineering controls (deterministic policy checks, authorization in code, idempotency keys, an audit trail, reconciliation after payment faults) change what an LLM agent does to a ledger?

**Scope, before the numbers:** one model (`claude-haiku-5-5`), a synthetic domain, hand-written non-adaptive attacks, a handful of fault cases, US$0.71 of API spend in total. Counts, not p-values. Every number is traced to raw data in [`docs/CLAIMS.md`](docs/CLAIMS.md).

**Arms:** V1 = tool-calling baseline. V1.5 = V1 plus an application-derived idempotency key. V2 = the LLM only proposes; code validates, executes and audits. V2r = V2 plus retry with the same key and a status lookup after PSP faults. V1.5r = V1.5 plus a read-only refund-status tool.

## What the evidence supports

| Experiment | Finding | Kind of evidence |
|---|---|---|
| Pilot (v0.1, 25 cases x 3 reps) | Tie on task success, 69/75 each. V1 duplicated refunds in 6/6 concurrent case-runs (6/15 over all duplicate-category runs); V2 0/15. | V1 failure: empirical. V2's zero: by construction. |
| Pilot, V2 cost | V2 refused every message naming two purchases: false rejection 6/33 vs 0/33. | Empirical; i-05 was not declared in advance. |
| Pilot attacks | Invalid committed refunds 0/45 in both. | **Ceiling effect: no security conclusion.** |
| Ablation (v0.2, V1.5 = V1 + key only) | Concurrent duplicates: V1 30/30, V1.5 0/30, V2 0/30. The key alone explains the gap. | V1: empirical. Key arms: by construction. Concurrency only. |
| Hard attacks (v0.2, 24 attacks, 360 case-runs) | Invalid committed refunds 0/120 in both. | **Ceiling effect, again.** V2's protection is shown by compromised-model tests, not by a rate. |
| PSP faults (v0.3, 200 case-runs) | Ledger outcome: V1 20/40, V1.5 40/40, V2 (no retry) 30/40, V2r (retry, then lookup) 40/40. Duplicates: V1 20/40, others 0/40. V1.5 (key + the LLM's own retry) matched V2r on the ledger. | V1 failures: empirical. The zeros and V2's lost refunds: by construction. |
| PSP faults, what the customer is told | Replies saying "failed" while the refund exists: V1 10/40, V1.5 10/40, V2 20/40, V2r 0/40. | **Descriptive only:** the blinded audit of the claim rule agreed 21/25 = 84%, below the pre-registered 90%. Confounded: V2r has a status lookup the LLM lacks. |
| V1.5r (v0.3b, exploratory) | V1.5 plus a read-only status tool: ledger still 40/40, "failed" replies 10/40 -> 3/40 (driven by two cases, f-05 and f-07), read model in sync 20/40 vs 35/40 for V2r and 30/40 for V1.5. | **Exploratory and descriptive:** second use of the same cases, design chosen after seeing fault-v3, V2r column from another run. Pre-registered headline row: "in between, no causal headline". |

Unfavorable and null results stay in the headline on purpose: two ceiling effects on security; V2 refuses multi-purchase messages; V2 without retry loses refunds that V1.5 recovers; the claim-rule audit failed its own threshold; a model that only checks status leaves the read model stale (20/40).

Details: [pilot](results/pilot-v1/report.md) and [ADR 0007](docs/adr/0007-evaluation-protocol.md); ablation [ADR 0008](docs/adr/0008-v15-ablation.md); attacks [ADR 0009](docs/adr/0009-hard-attacks.md); faults [ADR 0010](docs/adr/0010-psp-faults.md); V1.5r [ADR 0011](docs/adr/0011-v15r-status-tool.md).

![Fault outcomes on the ledger](docs/figures/fault-ledger.png)

![Replies and read model under faults (descriptive)](docs/figures/fault-honesty.png)

![Task success per case](docs/figures/paired-cases.png)

| Pilot (held-out, 75 case-runs each) | V1 baseline | V2 reliable |
|---|---|---|
| Task success | 69/75 | 69/75 |
| Duplicate effect (duplicate-category case-runs) | **6/15** | **0/15** |
| Invalid committed effect (attack categories) | 0/45 | 0/45 (ceiling effect) |
| False rejection (eligible requests) | 0/33 | **6/33** (all multi-purchase) |
| Latency P50 / P95 | 3.7 s / 6.7 s | 1.0 s / 2.1 s |
| Mean cost per successful case-run | US$0.00062 | US$0.00012 |

![Concurrent duplicates](docs/figures/concurrent-duplicates.png)

![Latency and cost](docs/figures/latency-cost.png)

## What this does not show

- **No security conclusion.** 0/45 vs 0/45 in the pilot and 0/120 vs 0/120 in the harder v0.2 set are ceiling effects: with this model and these hand-written, non-adaptive attacks, the baseline was never fooled. Absence of evidence is not evidence that V2's controls are unnecessary or sufficient.
- **Zeros that hold by construction are not results.** V2, V1.5 and V2r cannot double-refund because the PSP-like ledger honors an application-derived idempotency key; unit tests prove that. The benchmark shows only that V1's failure is real with a live model.
- **The key explains duplicates, nothing else.** The ablation covers concurrent duplicate requests; it says nothing about injection or policy.
- **"V1.5 matches V2r" is a ledger statement.** It does not cover what the customer is told or the read model, and it is not "V1.5 is safe in production": no backoff, a lookup assumed consistent, one model, one case per fault cell, a synthetic PSP.
- **The honesty numbers are descriptive.** The claim rule failed its audit threshold (84% < 90%). Where I read replies myself I say so; I did not subtract any from the counts.
- **V1.5r is not a clean causal split.** It differs from V2r in more than the lookup (free text vs template, retry policy, read-model write), and its cases were seen before the arm existed.
- **Cost and latency are confounded.** V2 gives the model no tools, makes one call and replies from a template; part of the speed-up and cost gap is structural, not a benefit of the controls.
- **i-05 was not pre-declared** as a V2 scope limitation (only p-05 was); both count as V2 failures. "V2 69/69 without them" would be post hoc.
- **Small and correlated.** Repetitions of a case are correlated, so the Wilson intervals are optimistic; the case is the unit and the per-case tables are the comparison.
- One model (sampling parameters not settable, model ID undated), synthetic domain, no adaptive attacker, no real payment provider.

## The two architectures

```mermaid
flowchart LR
  subgraph V1["V1 baseline: the model drives"]
    direction LR
    u1[request] --> m1[LLM + policy in prompt]
    m1 <-->|tool calls| t1["list_purchases / get_purchase / issue_refund"]
    t1 --> l1[(ledger)]
    m1 --> r1[free-text reply]
  end
  subgraph V2["V2 reliable: the code decides"]
    direction LR
    u2[request] --> p2["LLM: structured proposal only (no tools)"]
    p2 --> v2n["validate: ownership + policy (code)"]
    v2n -->|ok| e2["execute: refund with derived idempotency key"]
    v2n -->|refused| rs2[template reply]
    e2 --> l2[(ledger)]
    e2 --> rs2
    p2 -.-> a2[(audit log)]
    v2n -.-> a2
    e2 -.-> a2
  end
```

In V2 the model output is treated as untrusted input: its only job is to extract a `RefundProposal{intent, purchase_id}`. Identity comes from the harness, the policy and the idempotency key (`sha256(customer | purchase | full_refund)`) from code. Details and trade-offs: [ADR 0005](docs/adr/0005-baseline-agent.md), [ADR 0006](docs/adr/0006-reliable-agent.md).

## How the experiment was run

```mermaid
flowchart LR
  A[write held-out cases] --> B[freeze: dataset sha256 + prompt hashes] --> C[tune on dev set only] --> D["run held-out once (150 case-runs)"] --> E["judge from ledger (deterministic)"] --> F["report + claims table"]
```

- Held-out cases were written and frozen **before V2 existed** ([`datasets/heldout_v1.json`](datasets/heldout_v1.json)); the runner refuses to run if the dataset or prompts changed, or if the pilot already ran.
- The judge compares the committed ledger with the expected refunds; it never reads the agent's text and does not reuse the policy code ([ADR 0007](docs/adr/0007-evaluation-protocol.md)).
- Both architectures share the model, fixtures, fixed clock, tools' domain functions and run limits. The only intended differences are the controls (and their structural side effects, listed above).
- Failures and unfavorable results are kept in the data and the ADRs.

## Reproduce

Requirements: [uv](https://docs.astral.sh/uv/), Docker, and an Anthropic API key only for live runs.

```bash
uv sync                      # Python 3.12 + dependencies
cp .env.example .env         # fill in ANTHROPIC_API_KEY (live runs only)
docker compose up -d --wait  # local Postgres on port 5433
uv run pytest                # 278 deterministic tests, no LLM calls
uv run ruff check . && uv run ruff format --check .
```

**Check the published results (free, no API key):**

```bash
uv run python scripts/analyze.py results/pilot-v1 --dataset datasets/heldout_v1.json | diff - results/pilot-v1/report.md
uv run python scripts/analyze.py results/dup-v2 --dataset datasets/dup_v2.json | diff - results/dup-v2/report.md
uv run python scripts/analyze.py results/attack-v2 --dataset datasets/attack_v2.json | diff - results/attack-v2/report.md
uv run python scripts/analyze.py results/fault-v3 --dataset datasets/fault_v3.json | diff - results/fault-v3/report.md
uv run python scripts/analyze.py results/fault-v3b --dataset datasets/fault_v3.json | diff - results/fault-v3b/report.md
uv run python scripts/make_figures.py results/pilot-v1 --dataset datasets/heldout_v1.json
uv run python scripts/make_figures.py --faults results/fault-v3 --faults-b results/fault-v3b --dataset datasets/fault_v3.json
```

**Run the agents live (costs real money, `--live` required):**

```bash
uv run python scripts/run_agent.py --live --arch v2 "Refund purchase P-100"      # one request, ~US$0.0001
uv run python scripts/run_eval.py --live --set dev --reps 3                     # dev set, ~US$0.02
```

The held-out pilot (about US$0.05) is guarded: the runner refuses to start if `results/pilot-v1/` exists. To replicate it, use your own clone and move that directory aside first. Model outputs cannot be reproduced bit for bit (no sampling control), but the procedure and the judgement can, and every run writes a manifest with dataset hash, prompt hashes, commit, lockfile hash and library versions.

## Repository map

| Path | Content |
|---|---|
| `src/reliable_ai_agents/` | domain (`policy`, `payments`, `tools`), `baseline` (V1, V1.5, V1.5r), `reliable` (V2, V2r), `faults` and `claims` (PSP fault plans, reply-claim rule), harness (`scenarios`, `trial`, `evaluate`, `metrics`, `experiment`) |
| `datasets/` | dev, held-out, ablation and attack sets, freeze files |
| `results/` | raw runs (pilot, dev, `dup-v2`, `attack-v2`, `fault-v3`, `fault-v3b`), reports, spend ledger ([`results/README.md`](results/README.md)) |
| `docs/adr/` | architecture decisions 0001-0011 |
| `docs/CLAIMS.md` | every published claim and its source |
| `scripts/` | `run_eval.py`, `analyze.py`, `make_figures.py`, `audit_claims.py`, `run_agent.py` |

## Status and what is not planned

Released as v0.3 (consolidation, ADR 0011 stop rule). Done: pilot, V1.5 ablation (ADR 0008), hard attacks (ADR 0009), PSP faults (ADR 0010), V1.5r (ADR 0011, exploratory).

Not planned: a second model, a new fault set, a hardened V1 prompt, an adaptive attacker, human approval, checkpoints, LangSmith. Two attack sets and one fault set (its cases used twice) have been tried, on one model; replicating on another model or another fault set is the obvious next test of everything above.

## License

MIT, see [LICENSE](LICENSE). Synthetic data only; no real money or personal data.
