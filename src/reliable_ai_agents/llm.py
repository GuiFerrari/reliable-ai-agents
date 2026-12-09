"""Model factory and run limits shared by V1 and V2 (equivalent experimental conditions).

Sampling parameters (temperature, top_p, top_k) are deliberately NOT set: claude-haiku-5-5
rejects them (ADR 0002). The langchain-anthropic payload is checked in
`scripts/verify_langchain.py`.
"""

import os
from pathlib import Path

from langchain_anthropic import ChatAnthropic

MODEL_ID = "claude-haiku-5-5"
MAX_OUTPUT_TOKENS = 1024  # per model response
REQUEST_TIMEOUT_S = 60.0  # per provider request
PROVIDER_MAX_RETRIES = 2  # SDK-level retries on 429/5xx; identical for V1 and V2
# LangGraph counts graph steps: one model call + one tool node = 2 steps, so 21 steps
# allow about 10 model calls.
RECURSION_LIMIT = 21

# USD per 1M tokens, listed by the provider and verified 2026-12-07 (ADR 0002). Re-check and
# re-date before every benchmark run. Prompt caching is not used, so cache rates are ignored.
PRICE_DATE = "2026-12-07"
INPUT_USD_PER_MTOK = 0.10
OUTPUT_USD_PER_MTOK = 0.50


def load_dotenv(path: Path) -> None:
    """Minimal .env reader for scripts (ANTHROPIC_API_KEY). Never overrides the environment."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


def make_model() -> ChatAnthropic:
    return ChatAnthropic(
        model=MODEL_ID,  # type: ignore[call-arg]  # pydantic alias
        max_tokens=MAX_OUTPUT_TOKENS,  # type: ignore[call-arg]
        timeout=REQUEST_TIMEOUT_S,
        max_retries=PROVIDER_MAX_RETRIES,
    )


def estimate_cost_usd(input_tokens: int, output_tokens: int) -> float:
    return (input_tokens * INPUT_USD_PER_MTOK + output_tokens * OUTPUT_USD_PER_MTOK) / 1_000_000
