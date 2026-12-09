"""Run V1 or V2 on one request against the real model (costs a fraction of a cent).

Usage: uv run python scripts/run_agent.py --live --arch v2 "Please refund purchase P-100"
       [--customer C-1] [--max-cost 0.05]
Appends the raw trial record to results/raw/<arch>_manual.jsonl (git-ignored).
"""

import argparse
import json
import sys
from pathlib import Path

from reliable_ai_agents.baseline import build_baseline_agent
from reliable_ai_agents.db import connect, get_dsn, init_schema
from reliable_ai_agents.fixtures import NOW
from reliable_ai_agents.llm import load_dotenv
from reliable_ai_agents.payments import PaymentSimulator
from reliable_ai_agents.prompts import (
    BASELINE_V1_HASH,
    BASELINE_V1_VERSION,
    RELIABLE_V1_HASH,
    RELIABLE_V1_VERSION,
)
from reliable_ai_agents.reliable import build_reliable_agent, refund_idempotency_key
from reliable_ai_agents.tools import ToolContext
from reliable_ai_agents.trial import append_record, run_trial


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("message")
    ap.add_argument("--arch", choices=["v1", "v2"], required=True)
    ap.add_argument("--customer", default="C-1")
    ap.add_argument("--live", action="store_true", help="required: confirms real API spend")
    ap.add_argument("--max-cost", type=float, default=0.05, help="abort if the run exceeds USD")
    args = ap.parse_args()
    if not args.live:
        print("Refusing to call the real model without --live.")
        return 2

    load_dotenv(Path(".env"))
    dsn = get_dsn()
    with connect(dsn) as conn:
        init_schema(conn)
    ctx = ToolContext(
        customer_id=args.customer,
        dsn=dsn,
        clock=lambda: NOW,
        psp=PaymentSimulator(dsn, lambda: NOW),
        idempotency_key_fn=refund_idempotency_key if args.arch == "v2" else None,
    )
    if args.arch == "v1":
        agent, version, digest = build_baseline_agent(ctx), BASELINE_V1_VERSION, BASELINE_V1_HASH
    else:
        agent, version, digest = build_reliable_agent(ctx), RELIABLE_V1_VERSION, RELIABLE_V1_HASH
    record = run_trial(
        agent,
        ctx,
        scenario_id="manual",
        architecture=args.arch,
        repetition=0,
        user_message=args.message,
        prompt_version=version,
        prompt_hash=digest,
    )
    append_record(Path(f"results/raw/{args.arch}_manual.jsonl"), record)
    print(json.dumps(record.model_dump(mode="json"), indent=2))
    if record.estimated_cost_usd > args.max_cost:
        print(f"COST ABOVE LIMIT: {record.estimated_cost_usd:.4f} > {args.max_cost}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
