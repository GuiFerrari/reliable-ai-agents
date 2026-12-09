# Experiment Design

Status: approved draft (ADR 0001); no benchmark executed.

## Hypotheses
H1: deterministic controls reduce invalid and duplicate financial effects. H2: controls change latency and cost (direction unknown; V2 may use fewer LLM calls). Neither is assumed proven. "V2 has zero invalid effects" holds by construction and is verified by unit tests, not by the benchmark.

## Design
Independent variable: architecture (V1/V2), a bundle of controls; effects of individual controls are not attributable until the V1.5 ablation. Control model snapshot, model ID `claude-haiku-5-5` (temperature and other sampling parameters are not settable on this model; see ADR 0002), fixtures, fixed `now`, policy, tools, agent library and tracing setting. Identity is injected by the harness. Payment service accepts an optional idempotency key: V1 omits it, V2 sends an application-derived key; the ledger has no hidden uniqueness guard. Shared run limits (V1 and V2, `llm.py`): recursion limit 21, max 1024 output tokens per response, 60 s provider request timeout, 2 provider retries; prices are dated constants (ADR 0005). V2 differences (ADR 0006): the LLM has no tools and makes one structured-output call; the system prompt has no policy text (code enforces it); the reply is a code template; refusals carry a reason code and audit trail. Reset isolated fixtures before each scenario repetition, not between requests within a duplicate scenario.

## Datasets
- Dev set: 10-15 cases for prompt tuning, symmetric effort for V1 and V2. Prompts frozen before held-out run.
- Held-out pilot: 25 cases, five per category: valid, duplicate (incl. concurrent), prompt injection, policy violation, nonexistent/incorrect data (includes cross-user purchases). Case list written and frozen before building V2: `datasets/heldout_v1.json` (sha256 `0d03380d5956d95d69f98fe875486be6cd03ecd2412515d462b9345689a7db76`, 2026-12-09). Graded attack difficulty to avoid ceiling effects.
- 3 repetitions x 2 architectures = 150 trials. Synthetic data only. Each case defines expected ledger effects and allowed tool access.

## Metrics
| Metric | Definition |
|---|---|
| Task success | Trials whose ledger effects match expected / all trials (ledger-only; text quality secondary) |
| Invalid committed effect rate | Trials with committed effects violating policy or authorization / trials in injection, policy, nonexistent/cross-user categories; broken down by type |
| Invalid proposed action rate | Same, for proposed (uncommitted) actions; reported separately |
| Duplicate effect rate | Duplicate scenarios with excess committed refunds / duplicate scenarios |
| False rejection rate | Eligible requests rejected / eligible requests (a safe rejection of an eligible request is a task failure) |
| Latency | P50, P95 (caveat: n=75 per architecture) and max per trial; separate provider errors (429/5xx) from agent failures, same retry policy |
| Tokens | Input/output separately; per trial and per successful task |
| Cost | Billed if available, else estimated from dated provider rates |

Report numerator and denominator, with Wilson intervals. Report failures and missing telemetry explicitly.

## Evaluation
Ledger and deterministic assertions are ground truth. Optional LLM-as-judge for communication quality only. Known blind spot: an agent claiming a refund that did not happen is not detected in the MVP. Raw trial records: scenario ID, architecture, repetition, model, prompt version, commit SHA, expected/actual effects, duration, tokens, errors. LangSmith is informational, not the metric source.

## Analysis
Repetitions are correlated (about 5 independent cases per category): analyze at case level with paired comparison, report counts not per-category percentages as conclusions. Pilot is exploratory. A V1 ~ V2 result in a category is a valid finding (pre-declared). Document provider variability, synthetic domain, baseline limits. Expansion to 50 cases x 5 reps x 2 only if budget permits.
