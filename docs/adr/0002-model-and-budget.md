# ADR 0002: Model selection and API budget

Status: Accepted (2026-12-07), pending Phase 1 technical verification

## Context
The project needs one paid, low-cost LLM for both architectures. Free tiers were rejected: daily request limits (reported ~500/day by third-party sources, unconfirmed by the provider) are below the ~600 calls of a full pilot run, rate limits distort latency, and cost would have to be estimated instead of measured.

## Decision
- Model: Claude Haiku 5.5, used for V1, V2 and the dev set. Listed price (official Anthropic docs, verified 2026-12-07): $0.10 input / $0.50 output per 1M tokens for prompts up to 100K. Prices must be re-checked and dated in results.
- Budget: hard cap US$10 for the whole project, alert at US$5, set as a spend limit in the provider console.
- The runner records cumulative cost per trial and aborts a benchmark run above a configured limit (initial: US$3 per run).
- CI never calls the LLM; only dev-set and benchmark runs do.
- Fallback if verification fails: GPT-5.4 nano ($0.20/$1.25 per 1M tokens, OpenAI page).

## Phase 1 verification checklist
1. Whether `temperature` can be fixed and which reasoning parameters exist; if not, record as a limitation.
2. A pinnable model snapshot identifier.
3. Tool calling and structured output support, plus `langchain-anthropic` / LangGraph compatibility and versions.

## Alternatives
Gemini free tier (limits, latency validity); Gemini 3.1 Flash-Lite and GPT-5.4 nano paid (higher price; Gemini prices came only from third parties); mixed models across dev and eval (violates consistent configuration).

## Consequences
A small model is a realistic production-cost baseline but not the strongest; model comparison is deferred to v1.0. The Anthropic model is also the author of this analysis, so the recommendation was weighed with that bias in mind and the fallback stays available.

## Evidence
Estimated ~US$0.30 per full 150-trial run, ~US$2-3 total including dev and reruns. Estimate only; actual consumption will come from trial records.
