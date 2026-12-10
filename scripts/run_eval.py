"""Run a dataset against V1 and/or V2 with the real model (costs real money; needs --live).

Usage: uv run python scripts/run_eval.py --live --set dev --reps 1 [--arch v1 v2]
       uv run python scripts/run_eval.py --live --set heldout --reps 3   # needs the freeze file
Writes results/<run_id>/{manifest.json,trials.jsonl}; cumulative spend goes to
results/spend.jsonl. Analyze with scripts/analyze.py.
"""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from reliable_ai_agents.db import connect, get_dsn, init_schema
from reliable_ai_agents.evaluate import Evaluation
from reliable_ai_agents.experiment import (
    CostLimitExceeded,
    SpendLedger,
    architectures,
    build_manifest,
    check_freeze,
    plan_runs,
    run_experiment,
)
from reliable_ai_agents.llm import load_dotenv
from reliable_ai_agents.scenarios import load_dataset
from reliable_ai_agents.trial import CaseRecord

DATASETS = {"dev": Path("datasets/dev_v1.json"), "heldout": Path("datasets/heldout_v1.json")}
FREEZE = Path("datasets/pilot_freeze.json")
# Rough worst case per case-run for the pre-flight estimate (observed: V1 ~0.0004, V2 ~0.0001).
WORST_CASE_PER_CASE_RUN_USD = 0.01


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=sorted(DATASETS), required=True)
    ap.add_argument("--arch", nargs="+", choices=["v1", "v2"], default=["v1", "v2"])
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--seed", type=int, default=20261209)
    ap.add_argument("--cases", nargs="*", help="only these case ids (dev debugging)")
    ap.add_argument("--live", action="store_true", help="required: confirms real API spend")
    ap.add_argument("--max-cost", type=float, default=0.50, help="abort the run above USD")
    args = ap.parse_args()
    if not args.live:
        print("Refusing to call the real model without --live.")
        return 2

    dataset = load_dataset(DATASETS[args.set])
    archs = {n: a for n, a in architectures().items() if n in args.arch}
    if args.set == "heldout":
        if args.cases:
            print("held-out runs must use the whole dataset.")
            return 2
        check_freeze(FREEZE, dataset, archs)
        if Path("results/pilot-v1").exists():
            print("The held-out pilot already ran; it is not repeated (EXPERIMENT_DESIGN).")
            return 2
    cases = [c for c in dataset.cases if not args.cases or c.id in args.cases]
    plan = plan_runs(cases, args.arch, args.reps, args.seed)
    spend = SpendLedger(Path("results/spend.jsonl"))
    worst = len(plan) * WORST_CASE_PER_CASE_RUN_USD
    print(
        f"{len(plan)} case-runs; worst-case estimate US${worst:.2f}; spent so far "
        f"US${spend.total():.4f}; --max-cost US${args.max_cost}"
    )

    run_id = (
        "pilot-v1" if args.set == "heldout" else f"{args.set}-{datetime.now(UTC):%Y%m%dT%H%M%S}"
    )
    out_dir = Path("results") / run_id
    out_dir.mkdir(parents=True, exist_ok=False)
    load_dotenv(Path(".env"))
    dsn = get_dsn()
    with connect(dsn) as conn:
        init_schema(conn)
    manifest = build_manifest(
        run_id, dataset, archs, plan, reps=args.reps, seed=args.seed, max_cost=args.max_cost
    )
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))

    def progress(rec: CaseRecord, ev: Evaluation) -> None:
        print(
            f"{rec.case_id:5} {rec.architecture} rep{rec.repetition} try{rec.attempt} "
            f"success={ev.success} {ev.failure_class} ${rec.estimated_cost_usd:.5f} "
            f"{rec.duration_ms}ms"
        )

    try:
        cost = run_experiment(
            plan,
            archs,
            dsn=dsn,
            out_dir=out_dir,
            run_id=run_id,
            max_cost=args.max_cost,
            spend=spend,
            on_result=progress,
        )
    except CostLimitExceeded as exc:
        print(f"ABORTED: {exc}")
        return 1
    print(f"done: US${cost:.4f} this run, US${spend.total():.4f} cumulative -> {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
