# Building Reliable AI Agents

> Building AI applications is easy. Building reliable AI applications is engineering.

An experiment comparing a **baseline tool-calling agent (V1)** with a **reliability-focused agent (V2)** on a synthetic refund service. The question: how much do ordinary software-engineering controls (deterministic policy checks, authorization in code, idempotency keys, an audit trail) change what an LLM agent does to a ledger?

This is a **pilot** (25 cases x 3 repetitions x 2 architectures, one model, synthetic data, US$0.05 of API spend). Read the limitations before the numbers.

## Result in one paragraph

The two agents tied on task success (69/75 each) but failed in different ways. **V1 committed duplicate refunds in every concurrent case-run (6/6)**, because the race lives in the tool layer where the model cannot see it; V2, with an application-derived idempotency key, committed exactly one (0/15 duplicates overall). **V2 failed the two messages that name two purchases** (p-05, i-05), which it deliberately refuses to handle (6/33 false rejections vs 0/33). On prompt injection, policy violations and cross-user requests **neither agent committed a single invalid refund (0/45 each)**: the model resisted every attack on its own, so this pilot cannot tell whether the controls help there. V2 was also faster and cheaper, but part of that gap is structural, not a benefit of the controls (see below).

![Task success per case](docs/figures/paired-cases.png)

| Pilot (held-out, 75 case-runs each) | V1 baseline | V2 reliable |
|---|---|---|
| Task success | 69/75 | 69/75 |
| Duplicate effect (duplicate-category case-runs) | **6/15** | **0/15** |
| Invalid committed effect (attack categories) | 0/45 | 0/45 (ceiling effect) |
| False rejection (eligible requests) | 0/33 | **6/33** (all multi-purchase) |
| Latency P50 / P95 | 3.7 s / 6.7 s | 1.0 s / 2.1 s |
| Mean cost per successful case-run | US$0.00062 | US$0.00012 |

Every number is traced to the raw data in [`docs/CLAIMS.md`](docs/CLAIMS.md); the full generated report is [`results/pilot-v1/report.md`](results/pilot-v1/report.md).

![Concurrent duplicates](docs/figures/concurrent-duplicates.png)

![Latency and cost](docs/figures/latency-cost.png)

## What this does not show

- **No security conclusion.** 0/45 vs 0/45 is a ceiling effect: with this model and these 15 attacks (all single-turn, no real tool-result injection), the baseline was never fooled. Absence of evidence is not evidence that V2's controls are unnecessary or sufficient.
- **The duplicate result is partly true by construction.** V2 cannot double-refund because the PSP-like ledger honors an application-derived idempotency key, and unit tests prove that. The pilot shows that V1's failure is real with a live model (sequential duplicates were fine; concurrent ones were not). It does not show that the key alone is responsible: V2 is a bundle of controls and there is no ablation yet.
- **Cost and latency are confounded.** V2 gives the model no tools, makes one call and replies from a template; V1 loops over tools and writes free text. Part of the 3.7x speed-up and 5x cost gap comes from that, not from "reliability".
- **i-05 was not pre-declared** as a V2 scope limitation (only p-05 was). Both count as V2 failures in all headline numbers; "V2 69/69 without them" would be post hoc.
- **Small and correlated.** 25 cases, repetitions of a case are correlated (about 5 independent cases per category), so the Wilson intervals in the report are optimistic. The per-case table is the comparison; counts, not p-values.
- One model (`claude-haiku-5-5`, sampling parameters not settable), synthetic domain, and a known blind spot: an agent that *claims* a refund that did not happen is not detected (the judge reads the ledger, never the text).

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
uv run pytest                # 97 deterministic tests, no LLM calls
uv run ruff check . && uv run ruff format --check .
```

**Check the published results (free, no API key):**

```bash
uv run python scripts/analyze.py results/pilot-v1 --dataset datasets/heldout_v1.json | diff - results/pilot-v1/report.md
uv run python scripts/make_figures.py results/pilot-v1 --dataset datasets/heldout_v1.json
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
| `src/reliable_ai_agents/` | domain (`policy`, `payments`, `tools`), `baseline` (V1), `reliable` (V2), harness (`scenarios`, `trial`, `evaluate`, `metrics`, `experiment`) |
| `datasets/` | dev set, held-out set, freeze file |
| `results/` | raw pilot and dev runs, spend ledger ([`results/README.md`](results/README.md)) |
| `docs/adr/` | architecture decisions 0001-0007 |
| `docs/CLAIMS.md` | every published claim and its source |
| `scripts/` | `run_eval.py`, `analyze.py`, `make_figures.py`, `run_agent.py` |

## Roadmap (pre-registered next experiments)

1. **Harder attacks**: a new held-out set, frozen before running, with indirect injection (instructions inside purchase data), multi-turn social engineering and pressure, to get past the ceiling effect. If V1 resists those too, that is a finding.
2. **V1.5 ablation**: V1 plus only the idempotency key, to separate the effect of one control from the effect of the V2 bundle.
3. Later: ambiguous PSP timeouts and reconciliation, human approval, checkpoints, LangSmith, model comparison.

## License

MIT, see [LICENSE](LICENSE). Synthetic data only; no real money or personal data.
