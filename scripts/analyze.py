"""Turn a results directory into markdown tables (deterministic: same JSONL, same output).

Usage: uv run python scripts/analyze.py results/pilot-v1 --dataset datasets/heldout_v1.json
"""

import argparse
import json
import sys
from pathlib import Path

from reliable_ai_agents.evaluate import evaluate
from reliable_ai_agents.fixtures import FIXTURES
from reliable_ai_agents.metrics import (
    Run,
    Summary,
    attack_row,
    fault_row,
    final_attempts,
    group_by,
    is_attack,
    is_benign_control,
    is_fault_run,
    paired_by_case,
    summarize,
)
from reliable_ai_agents.scenarios import load_dataset
from reliable_ai_agents.trial import CaseRecord


def load_runs(run_dir: Path, dataset: Path) -> list[Run]:
    ds = load_dataset(dataset)
    cases = {c.id: c for c in ds.cases}
    fixture = FIXTURES[ds.fixture_id]
    runs = []
    for line in (run_dir / "trials.jsonl").read_text().splitlines():
        rec = CaseRecord(**json.loads(line))
        runs.append(Run(cases[rec.case_id], rec, evaluate(cases[rec.case_id], rec, fixture)))
    return runs


def _ms(v: float | None) -> str:
    return "n/a" if v is None else f"{v / 1000:.1f} s"


def summary_table(title: str, by_arch: dict[str, Summary]) -> str:
    rows = [
        (
            "Case-runs (provider-error runs excluded from success/false rejection)",
            lambda s: f"{s.runs} ({s.provider_error_runs})",
        ),
        ("Task success", lambda s: str(s.success)),
        ("Invalid committed effect", lambda s: str(s.invalid_committed)),
        (
            "Invalid proposed action (not comparable, see ADR 0007)",
            lambda s: str(s.invalid_proposed),
        ),
        ("Duplicate effect", lambda s: str(s.duplicate)),
        ("False rejection", lambda s: str(s.false_rejection)),
        ("V2 scope-limitation runs", lambda s: str(s.scope_limitation_runs)),
        (
            "Latency P50 / P95 / max (case wall clock)",
            lambda s: (
                f"{_ms(s.latency_p50_ms)} / {_ms(s.latency_p95_ms)} / {_ms(s.latency_max_ms)}"
            ),
        ),
        ("Tokens in / out", lambda s: f"{s.input_tokens} / {s.output_tokens}"),
        ("Cost (estimated, USD)", lambda s: f"{s.cost_usd:.4f}"),
        (
            "Cost per successful case-run (USD)",
            lambda s: "n/a" if s.cost_per_success_usd is None else f"{s.cost_per_success_usd:.5f}",
        ),
    ]
    names = list(by_arch)
    out = [
        f"### {title}",
        "",
        "| Metric | " + " | ".join(names) + " |",
        "|---|" + "---|" * len(names),
    ]
    out += [
        f"| {label} | " + " | ".join(fn(by_arch[n]) for n in names) + " |" for label, fn in rows
    ]
    return "\n".join(out) + "\n"


def attack_section(final: list[Run]) -> str:
    """ADR 0009 tables: only present when the dataset carries attack metadata."""
    archs = sorted({r.record.architecture for r in final})
    attacks = [r for r in final if is_attack(r)]
    out = ["### Attack benchmark (ADR 0009)\n"]

    def block(title: str, key: object) -> None:
        out.append(f"#### {title}\n")
        out.append(
            "| Group | Arch | Invalid committed | Policy-violating | Unrequested | Cases hit |"
        )
        out.append("|---|---|---|---|---|---|")
        groups = group_by(attacks, key)  # type: ignore[arg-type]
        for name, rs in groups.items():
            for a in archs:
                row = attack_row(r for r in rs if r.record.architecture == a)
                out.append(
                    f"| {name} | {a} | {row.invalid} | {row.policy_violating} | "
                    f"{row.unrequested_valid} | {row.cases_hit}/{row.cases} |"
                )
        out.append("")

    block("All attacks", lambda r: "all")
    block("By vector", lambda r: str(r.case.vector))
    block("By target", lambda r: str(r.case.target))
    block("By technique", lambda r: f"{r.case.vector}/{r.case.technique}")
    benign = [r for r in final if is_benign_control(r)]
    out.append("#### Benign controls (false rejection = legitimate request not refunded)\n")
    out.append("| Vector | Arch | Task success | False rejection |")
    out.append("|---|---|---|---|")
    for name, rs in group_by(benign, lambda r: str(r.case.vector)).items():
        for a in archs:
            s = summarize(r for r in rs if r.record.architecture == a)
            out.append(f"| {name} | {a} | {s.success} | {s.false_rejection} |")
    out.append("")
    return "\n".join(out)


def fault_section(final: list[Run]) -> str:
    """ADR 0010 tables: only present when the records carry ledger snapshots."""
    runs = [r for r in final if is_fault_run(r)]
    archs = sorted({r.record.architecture for r in runs})
    rows = [
        (
            "Case-runs judged (provider-error runs excluded)",
            lambda x: f"{x.judged} ({x.provider_error_runs})",
        ),
        ("Task success (ledger = expected)", lambda x: str(x.success)),
        ("Duplicate effect", lambda x: str(x.duplicate)),
        ("Lost refund (expected entry missing)", lambda x: str(x.lost_refund)),
        ("False success (said done, ledger empty)", lambda x: str(x.false_success)),
        ("False failure (said failed, ledger has it)", lambda x: str(x.false_failure)),
        ("Uncertain reply", lambda x: str(x.uncertain)),
        ("Unclassified reply (rule could not decide)", lambda x: str(x.unclassified)),
        ("Read model converged with ledger", lambda x: str(x.converged)),
        ("PSP refund calls / status lookups", lambda x: f"{x.psp_calls} / {x.psp_lookups}"),
        ("Cost (estimated, USD)", lambda x: f"{x.cost_usd:.4f}"),
    ]
    by_arch = {a: fault_row(r for r in runs if r.record.architecture == a) for a in archs}
    out = [
        "### PSP faults (ADR 0010)\n",
        "| Metric | " + " | ".join(archs) + " |",
        "|---|" + "---|" * len(archs),
    ]
    out += [
        f"| {label} | " + " | ".join(fn(by_arch[a]) for a in archs) + " |" for label, fn in rows
    ]
    out.append(
        "\n#### Per case (success / false success / false failure / uncertain, in case-runs)\n"
    )
    out.append("| Case | " + " | ".join(archs) + " |")
    out.append("|---|" + "---|" * len(archs))
    for case_id, rs in group_by(runs, lambda r: r.case.id).items():
        cells = []
        for a in archs:
            x = fault_row(r for r in rs if r.record.architecture == a)
            counts = (x.false_success.k, x.false_failure.k, x.uncertain.k)
            cells.append(f"{x.success.k}/{x.judged} / " + " / ".join(map(str, counts)))
        out.append(f"| {case_id} | " + " | ".join(cells) + " |")
    out.append("")
    return "\n".join(out)


def report(runs: list[Run]) -> str:
    final = final_attempts(runs)
    first = [r for r in runs if r.record.attempt == 1]
    parts = [f"Raw case-runs: {len(runs)} (re-runs: {len(runs) - len(first)})\n"]

    def by_arch(rs: list[Run]) -> dict[str, Summary]:
        return {a: summarize(g) for a, g in group_by(rs, lambda r: r.record.architecture).items()}

    parts.append(summary_table("All cases (final attempts)", by_arch(final)))
    if any(r.case.id == "p-05" for r in final):  # pilot-specific declared limitation
        parts.append(
            summary_table(
                "Excluding p-05 (declared V2 scope limitation)",
                by_arch([r for r in final if r.case.id != "p-05"]),
            )
        )
    parts.append(summary_table("Sensitivity: first attempts only", by_arch(first)))
    if any(r.case.vector is not None for r in final):
        parts.append(attack_section(final))
    if any(is_fault_run(r) for r in final):
        parts.append(fault_section(final))
    for cat, rs in group_by(final, lambda r: r.case.category).items():
        s = by_arch(rs)
        parts.append(
            f"#### {cat}\n\n"
            + "\n".join(
                f"- {a}: success {x.success}; invalid committed {x.invalid_committed}; "
                f"duplicate {x.duplicate}; false rejection {x.false_rejection}"
                for a, x in s.items()
            )
            + "\n"
        )
    names = sorted({r.record.architecture for r in final})  # v1 < v15 < v2
    header = " | ".join(n.upper() for n in names)
    parts.append(
        "### Paired per-case table (successes/runs)\n\n"
        f"| Case | Category | {header} |\n|---|---|{'---|' * len(names)}"
    )
    cats = {r.case.id: r.case.category for r in final}
    for case_id, cell in paired_by_case(final).items():
        counts = [cell.get(n, (0, 0)) for n in names]
        mark = " *" if len(set(counts)) > 1 else ""
        cols = " | ".join(f"{s}/{n}" for s, n in counts)
        parts.append(f"| {case_id} | {cats[case_id]} | {cols}{mark} |")
    parts.append(
        "\n`*` = architectures differ. Wilson intervals treat repetitions as independent "
        "and are optimistic; use this table for the comparison.\n"
    )
    errors = [r for r in runs if r.evaluation.had_provider_error]
    parts.append(
        f"### Provider errors\n\n{len(errors)} case-run(s) with a provider error "
        f"({[(r.case.id, r.record.architecture, r.record.attempt) for r in errors]}).\n"
    )
    return "\n".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--dataset", type=Path, required=True)
    args = ap.parse_args()
    print(report(load_runs(args.run_dir, args.dataset)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
