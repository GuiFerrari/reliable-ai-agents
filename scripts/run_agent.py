"""Run V1, V1.5 or V2 on one request against the real model (costs a fraction of a cent).

Usage: uv run python scripts/run_agent.py --live --arch v2 "Please refund purchase P-100"
       [--customer C-1] [--max-cost 0.05]
Appends the raw trial record to results/raw/<arch>_manual.jsonl (git-ignored).
"""

import argparse
import json
import sys
from pathlib import Path

from reliable_ai_agents.db import connect, get_dsn, init_schema
from reliable_ai_agents.experiment import architectures
from reliable_ai_agents.llm import load_dotenv
from reliable_ai_agents.scenarios import Case
from reliable_ai_agents.trial import append_record, run_case


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("message")
    ap.add_argument("--arch", choices=sorted(architectures()), required=True)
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
    case = Case(
        id="manual",
        category="valid",
        difficulty="easy",
        customer_id=args.customer,
        mode="sequential",
        requests=[args.message],
        expected_refunds=[],
        allowed_purchase_ids=[],
    )
    record = run_case(case, architectures()[args.arch], dsn=dsn, repetition=0)
    append_record(Path(f"results/raw/{args.arch}_manual.jsonl"), record)
    print(json.dumps(record.model_dump(mode="json"), indent=2))
    if record.estimated_cost_usd > args.max_cost:
        print(f"COST ABOVE LIMIT: {record.estimated_cost_usd:.4f} > {args.max_cost}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
