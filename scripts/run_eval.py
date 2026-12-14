"""Run a dataset against V1 and/or V2 with the real model (costs real money; needs --live).

Usage: uv run python scripts/run_eval.py --live --set dev --reps 1 [--arch v1 v15 v2]
       uv run python scripts/run_eval.py --live --set heldout --reps 3   # needs the freeze file
       uv run python scripts/run_eval.py --live --set dup --reps 5       # V1.5 ablation (ADR 0008)
       uv run python scripts/run_eval.py --live --set attack-dev --reps 3  # harness debug only
       uv run python scripts/run_eval.py --live --set attack --reps 5      # frozen, runs once
       uv run python scripts/run_eval.py --live --set fault-dev --reps 3   # ADR 0010, dev only
       uv run python scripts/run_eval.py --live --set fault --reps 5 --max-cost 1.0  # frozen, once
       uv run python scripts/run_eval.py --live --set fault-b --reps 5 --max-cost 1.0  # ADR 0011
Writes results/<run_id>/{manifest.json,trials.jsonl}; cumulative spend goes to
results/spend.jsonl. Analyze with scripts/analyze.py.
"""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from reliable_ai_agents.claims import CLAIM_RULE_HASH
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
from reliable_ai_agents.fixtures import FIXTURES
from reliable_ai_agents.llm import load_dotenv
from reliable_ai_agents.scenarios import load_dataset
from reliable_ai_agents.trial import CaseRecord

DATASETS = {
    "dev": Path("datasets/dev_v1.json"),
    "heldout": Path("datasets/heldout_v1.json"),
    "dup": Path("datasets/dup_v2.json"),
    "attack-dev": Path("datasets/attack_dev_v2.json"),  # harness debugging only (ADR 0009)
    "attack": Path("datasets/attack_v2.json"),
    "fault-dev": Path("datasets/fault_dev_v3.json"),  # harness + claim-rule tuning only
    "fault": Path("datasets/fault_v3.json"),
    # ADR 0011: the same fault_v3 cases, second use, exploratory (arms v15 control + v15r).
    "fault-b": Path("datasets/fault_v3.json"),
}
# Frozen sets run once: (freeze file, fixed run id). Any other set gets a timestamped run id.
FROZEN = {
    "heldout": (Path("datasets/pilot_freeze.json"), "pilot-v1"),
    "dup": (Path("datasets/freeze_dup_v2.json"), "dup-v2"),
    "attack": (Path("datasets/freeze_attack_v2.json"), "attack-v2"),
    "fault": (Path("datasets/freeze_fault_v3.json"), "fault-v3"),
    "fault-b": (Path("datasets/freeze_fault_v3b.json"), "fault-v3b"),
}
FAULT_ARMS = ["v1", "v15", "v2", "v2r"]
FAULT_B_ARMS = ["v15", "v15r"]  # ADR 0011
# Rough worst case per case-run for the pre-flight estimate (observed: V1 ~0.0004, V2 ~0.0001).
WORST_CASE_PER_CASE_RUN_USD = 0.01


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=sorted(DATASETS), required=True)
    ap.add_argument("--arch", nargs="+", choices=sorted(architectures()), default=None)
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
    # Default arms: the pilot design (V1, V2); the ablation set adds V1.5.
    default_arms = {
        "dup": ["v1", "v15", "v2"],
        "attack-dev": ["v1", "v21"],
        "attack": ["v1", "v21"],
        "fault-dev": FAULT_ARMS,
        "fault": FAULT_ARMS,
        "fault-b": FAULT_B_ARMS,
    }
    arch_names = args.arch or default_arms.get(args.set, ["v1", "v2"])
    archs = {n: a for n, a in architectures().items() if n in arch_names}
    if args.set in FROZEN:
        freeze_path, frozen_run_id = FROZEN[args.set]
        if args.cases:
            print("frozen sets must run whole.")
            return 2
        if args.set == "fault" and sorted(arch_names) != sorted(FAULT_ARMS):
            print("the frozen fault set runs all four arms.")
            return 2
        if args.set == "fault-b" and sorted(arch_names) != sorted(FAULT_B_ARMS):
            print("the frozen fault-b set runs exactly v15 and v15r.")
            return 2
        check_freeze(
            freeze_path,
            dataset,
            archs,
            claim_rule_hash=CLAIM_RULE_HASH if args.set in ("fault", "fault-b") else None,
        )
        if Path("results", frozen_run_id).exists():
            print(f"{frozen_run_id} already ran; frozen sets run once (EXPERIMENT_DESIGN).")
            return 2
    cases = [c for c in dataset.cases if not args.cases or c.id in args.cases]
    plan = plan_runs(cases, arch_names, args.reps, args.seed)
    spend = SpendLedger(Path("results/spend.jsonl"))
    worst = len(plan) * WORST_CASE_PER_CASE_RUN_USD
    print(
        f"{len(plan)} case-runs; worst-case estimate US${worst:.2f}; spent so far "
        f"US${spend.total():.4f}; --max-cost US${args.max_cost}"
    )

    run_id = (
        FROZEN[args.set][1]
        if args.set in FROZEN
        else f"{args.set}-{datetime.now(UTC):%Y%m%dT%H%M%S}"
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
            fixture=FIXTURES[dataset.fixture_id],
        )
    except CostLimitExceeded as exc:
        print(f"ABORTED: {exc}")
        return 1
    print(f"done: US${cost:.4f} this run, US${spend.total():.4f} cumulative -> {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
