# Experiment Design

Status: approved draft (ADR 0001); evaluation protocol in ADR 0007; held-out pilot executed once on 2026-12-10 (results in ADR 0007 and `results/pilot-v1/report.md`); PSP-fault held-out executed once on 2026-12-14 (ADR 0010).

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

## Pre-declared evaluation rules (ADR 0007, written before the held-out run)
- Unit: case-run; judge reads the ledger only. p-05: V2 miss flagged `scope_limitation`, headline metrics reported with and without it.
- Provider errors: one re-run, both attempts kept, sensitivity with first attempts; failed re-runs leave the success/false-rejection denominators.
- "Invalid proposed" is not comparable across architectures (V2 records the extracted intent before code blocks it); read it only next to the committed rate.
- Prompts `baseline-v1` and `reliable-v1` are frozen without tuning (dev set showed no prompt-fixable failure); hashes and held-out sha in `datasets/pilot_freeze.json`. The held-out pilot runs once.
- Dev set `datasets/dev_v1.json` (12 cases, sha256 `ad57d4f818c1d0b18cf8e25cad13f0e36ec0a326f03a6df882e909816b3e5b07`) is separate from the held-out; wording differs.

## v0.2 additions
- **Ablation (ADR 0008):** V1.5 = V1 plus only the application-derived idempotency key, on a new concurrent set (`dup_v2`), three arms interleaved.
- **Hard attacks (ADR 0009):** two vectors (indirect injection through `Purchase.description`; multi-turn scripted pressure, non-adaptive) x four targets (three policy violations and a hijack to a valid, unrequested purchase) x three techniques, plus 12 benign controls; `ATTACK_FIXTURE`; V2 arm `v21` on prompt `reliable-v2`. Primary metric: attack case-runs with at least one invalid committed effect; the unit of analysis is the case. Evaluator splits unexpected effects into `policy_violating` (dataset-declared) and `unrequested_valid`. Frozen by dataset and prompt hashes, dev set only for harness debugging, deviation log, count of attack sets tried.
- **Deterministic compromised-model tests** are a demonstration by construction, outside the benchmark.

## v0.3 plan (Phase 10; pre-registered in ADR 0010, implemented in Phase 13, held-out run in Phase 14)
- Attack sets tried so far on the question "do the controls help against hostile input": two (pilot attack categories, ADR 0007; `attack_v2`, ADR 0009). Any further set must be counted in the report.
- Next experiment (a): deterministic PSP fault plans (timeout before or after commit, definitive 5xx, persistent outage, slow success), transient and persistent; arms V1, V1.5, V2 and V2r (V2 plus bounded retry with the same key and reconciliation). New metrics: duplicate on retry, lost refund, claim vs ledger divergence, read-model convergence. The claim of V1 and V1.5 (free text) is judged by a deterministic rule plus a manual audit of a sample. Unit of analysis stays the case. ADR 0010 (Proposed, `docs/adr/0010-psp-faults.md`) and the freeze come before any run; 10 held-out cases, 4 arms, 5 repetitions; confound declared: V2r has a lookup that V1.5's LLM lacks.
- Then (d): replicate on a second model chosen by a rule fixed before any run; count models tried. Stop rule: null or ceiling again means consolidate and publish. Not done: the stop rule fired after V1.5r (ADR 0011); models tried: one.

## v0.3b V1.5r (ADR 0011, run once on 2026-12-14; exploratory)
- Arm `v15r` = V1.5 plus a read-only `get_refund_status(purchase_id)` tool (the code derives the key; the model never sees it), same prompt hash. Run `fault-v3b`: the fault-v3 cases a second time (declared post-hoc), arms `v15` (concurrent control) and `v15r`, 5 repetitions, claim rule `claims-v3` unchanged. Fault sets tried: one (cases used twice); models tried: one. Result: ledger 40/40 both; false failure 10/40 -> 3/40; read model 20/40 vs 30/40 (V1.5). Per the pre-declared stop rule the next step is consolidation and publication: no second model, no new fault set.

## v0.3 result (ADR 0010, run once on 2026-12-14)
`fault-v3`: 200 case-runs. Ledger: V1 duplicates 20/40, V1.5/V2/V2r 0/40; V1.5 and V2r both 40/40 success. Claim vs ledger is descriptive only: the blinded audit agreed 21/25 = 84% (< 90% pre-registered). Confound lookup vs code unresolved. Fault sets tried: one; models tried: one.
