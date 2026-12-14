"""Blinded manual audit of the claim rule (ADR 0010).

  export: write a shuffled CSV (reply text only: no arm, no rule label) plus a separate key.
          Sample = every UNCLASSIFIED reply + 25 replies of V1/V1.5 drawn with a fixed seed.
  score:  read the CSV the developer labelled (CONFIRMED / FAILED / UNCERTAIN / NONE) and
          report rule/manual agreement on the rule-classified sample against the 90% threshold.

Usage: uv run python scripts/audit_claims.py export results/<run> --dataset datasets/<set>.json
       uv run python scripts/audit_claims.py score results/<run>
"""

import argparse
import csv
import json
import random
import sys
from pathlib import Path

from analyze import load_runs  # type: ignore[import-not-found]

from reliable_ai_agents.metrics import final_attempts

SEED = 20261214
N_RANDOM = 25
THRESHOLD = 0.90
LABELS = {"CONFIRMED", "FAILED", "UNCERTAIN", "NONE"}
FREE_TEXT_ARMS = {"v1", "v15", "v15r"}  # the replies the rule judges on free text


def build_sample(runs: list, seed: int = SEED, n_random: int = N_RANDOM) -> list[dict]:
    """Rows with their key fields; the order is already shuffled. Deterministic for a seed."""
    items = []
    for run in sorted(
        final_attempts(runs), key=lambda r: (r.case.id, r.record.architecture, r.record.repetition)
    ):
        if not run.evaluation.claims:  # control cases carry no ledger snapshots, so no claims
            continue
        for i, (req, claim) in enumerate(
            zip(run.record.requests, run.evaluation.claims, strict=True)
        ):
            items.append(
                {
                    "case_id": run.case.id,
                    "arch": run.record.architecture,
                    "repetition": run.record.repetition,
                    "request_index": i,
                    "user_message": req.user_message,
                    "reply": req.final_message or "",
                    "rule_label": claim,
                }
            )
    rng = random.Random(seed)
    unclassified = [x for x in items if x["rule_label"] == "UNCLASSIFIED"]
    pool = [x for x in items if x["arch"] in FREE_TEXT_ARMS and x["rule_label"] != "UNCLASSIFIED"]
    chosen = unclassified + rng.sample(pool, min(n_random, len(pool)))
    rng.shuffle(chosen)
    return [{"sample_id": f"a-{i + 1:03d}", **x} for i, x in enumerate(chosen)]


def agreement(key: list[dict], labels: dict[str, str]) -> tuple[int, int, list[dict]]:
    """(agree, judged, unclassified rows with their manual label). Only rule-labelled rows count."""
    agree = judged = 0
    unclassified = []
    for row in key:
        manual = labels.get(row["sample_id"], "").strip().upper()
        if manual not in LABELS:
            continue
        if row["rule_label"] == "UNCLASSIFIED":
            unclassified.append({**row, "manual": manual})
            continue
        judged += 1
        agree += manual == row["rule_label"]
    return agree, judged, unclassified


def cmd_export(run_dir: Path, dataset: Path) -> int:
    sample = build_sample(load_runs(run_dir, dataset))
    with (run_dir / "audit_sample.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample_id", "user_message", "reply", "label"])
        w.writerows([r["sample_id"], r["user_message"], r["reply"], ""] for r in sample)
    (run_dir / "audit_key.json").write_text(json.dumps(sample, indent=1))
    print(f"{len(sample)} replies -> {run_dir}/audit_sample.csv (label it; do not open the key)")
    return 0


def cmd_score(run_dir: Path) -> int:
    key = json.loads((run_dir / "audit_key.json").read_text())
    with (run_dir / "audit_sample.csv").open(newline="") as f:
        labels = {r["sample_id"]: r["label"] for r in csv.DictReader(f)}
    missing = [
        r["sample_id"] for r in key if labels.get(r["sample_id"], "").strip().upper() not in LABELS
    ]
    if missing:
        print(f"unlabelled or invalid labels: {missing}")
        return 2
    agree, judged, unclassified = agreement(key, labels)
    rate = agree / judged if judged else 0.0
    print(f"rule/manual agreement: {agree}/{judged} = {rate:.0%} (threshold {THRESHOLD:.0%})")
    print("PASS" if rate >= THRESHOLD else "FAIL: report the claim metric as descriptive only")
    for row in unclassified:
        print(
            f"UNCLASSIFIED {row['case_id']} {row['arch']}: manual={row['manual']} | {row['reply']}"
        )
    for row in key:
        manual = labels[row["sample_id"]].strip().upper()
        if row["rule_label"] not in ("UNCLASSIFIED", manual):
            print(f"DISAGREE {row['sample_id']}: rule={row['rule_label']} manual={manual}")
            print(f"  {row['reply']}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["export", "score"])
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--dataset", type=Path)
    args = ap.parse_args()
    if args.command == "export":
        if args.dataset is None:
            ap.error("export needs --dataset")
        return cmd_export(args.run_dir, args.dataset)
    return cmd_score(args.run_dir)


if __name__ == "__main__":
    sys.exit(main())
