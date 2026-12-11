"""Draw the README figures from a results directory (deterministic: same JSONL, same data).

Usage: uv run python scripts/make_figures.py results/pilot-v1 --dataset datasets/heldout_v1.json \
           --out docs/figures
Every plotted value comes from `trials.jsonl` through the same evaluator as `analyze.py`.
"""

import argparse
import json
import statistics
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from reliable_ai_agents.evaluate import evaluate  # noqa: E402
from reliable_ai_agents.metrics import Run, final_attempts, paired_by_case  # noqa: E402
from reliable_ai_agents.scenarios import load_dataset  # noqa: E402
from reliable_ai_agents.trial import CaseRecord  # noqa: E402

# Validated with the dataviz palette script (blue/orange, adjacent CVD delta E > 26).
V1, V2 = "#257de0", "#f47230"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update(
    {
        "font.size": 10,
        "text.color": INK,
        "axes.edgecolor": GRID,
        "axes.labelcolor": MUTED,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    }
)


def load_runs(run_dir: Path, dataset: Path) -> list[Run]:
    cases = {c.id: c for c in load_dataset(dataset).cases}
    runs = []
    for line in (run_dir / "trials.jsonl").read_text().splitlines():
        rec = CaseRecord(**json.loads(line))
        runs.append(Run(cases[rec.case_id], rec, evaluate(cases[rec.case_id], rec)))
    return final_attempts(runs)


def fig_paired(runs: list[Run], out: Path) -> None:
    table = paired_by_case(runs)
    ids = list(table)
    cmap = LinearSegmentedColormap.from_list("succ", ["#f3f3f3", "#257de0"])
    fig, ax = plt.subplots(figsize=(4.6, 9))
    for row, cid in enumerate(ids):
        differ = table[cid]["v1"] != table[cid]["v2"]
        for col, arch in enumerate(["v1", "v2"]):
            k, n = table[cid][arch]
            ax.add_patch(
                plt.Rectangle(
                    (col, row), 1, 1, facecolor=cmap(k / n), edgecolor="white", linewidth=2
                )
            )
            ax.text(
                col + 0.5,
                row + 0.5,
                f"{k}/{n}",
                ha="center",
                va="center",
                color="white" if k / n > 0.6 else INK,
                fontweight="bold" if differ else "normal",
            )
        if differ:
            ax.add_patch(
                plt.Rectangle((0, row), 2, 1, fill=False, edgecolor=INK, linewidth=1.6, zorder=5)
            )
    ax.set_xlim(0, 2)
    ax.set_ylim(len(ids), 0)
    ax.set_xticks([0.5, 1.5], ["V1 baseline", "V2 reliable"])
    ax.xaxis.tick_top()
    ax.set_yticks([i + 0.5 for i in range(len(ids))], ids)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(
        "Task success per case (successes / repetitions)\noutlined = architectures differ",
        loc="left",
        fontsize=10,
        color=INK,
    )
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)


def fig_duplicates(runs: list[Run], out: Path) -> None:
    cases = ["d-03", "d-04"]
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.4), sharey=True)
    for ax, cid in zip(axes, cases, strict=True):
        for i, (arch, color) in enumerate([("v1", V1), ("v2", V2)]):
            reps = sorted(
                (r for r in runs if r.case.id == cid and r.record.architecture == arch),
                key=lambda r: r.record.repetition,
            )
            for j, r in enumerate(reps):
                n = len(r.record.ledger)
                x = i * 4 + j
                ax.bar(x, n, color=color, width=0.8)
                ax.text(x, n + 0.08, str(n), ha="center", color=INK)
        n_req = len(next(r for r in runs if r.case.id == cid).case.requests)
        ax.set_title(f"{cid}: {n_req} simultaneous requests", loc="left", fontsize=10)
        ax.set_xticks([1, 5], ["V1", "V2"])
        ax.set_ylim(0, 5)
        ax.yaxis.grid(True, color=GRID)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
    axes[0].set_ylabel("ledger entries (correct = 1)")
    fig.suptitle(
        "Concurrent duplicates: committed refunds per case-run (3 repetitions each)",
        x=0.01,
        ha="left",
        fontsize=10,
    )
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)


def fig_latency_cost(runs: list[Run], out: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.4))
    metrics = [
        ("Latency per case-run (s)", lambda r: r.record.duration_ms / 1000),
        ("Estimated cost per case-run (US$)", lambda r: r.record.estimated_cost_usd),
    ]
    for ax, (label, fn) in zip(axes, metrics, strict=True):
        for i, (arch, color) in enumerate([("v1", V1), ("v2", V2)]):
            vals = [fn(r) for r in runs if r.record.architecture == arch]
            jitter = [i + ((k * 37) % 21 - 10) / 60 for k in range(len(vals))]
            ax.scatter(jitter, vals, s=14, color=color, alpha=0.6, linewidths=0)
            med = statistics.median(vals)
            ax.hlines(med, i - 0.3, i + 0.3, color=INK, linewidth=2)
            fmt = f"{med:.1f} s" if "Latency" in label else f"${med:.5f}"
            ax.text(i + 0.34, med, f"median {fmt}", va="center", color=INK, fontsize=9)
        ax.set_xticks([0, 1], ["V1", "V2"])
        ax.set_xlim(-0.5, 1.9)
        ax.set_ylim(bottom=0)
        ax.set_ylabel(label)
        ax.yaxis.grid(True, color=GRID)
        ax.set_axisbelow(True)
        ax.tick_params(length=0)
    fig.suptitle(
        "75 case-runs per architecture. Not attributable to the controls alone:\n"
        "V2 has no tools, makes one LLM call and replies from a template (ADR 0006).",
        x=0.01,
        ha="left",
        fontsize=10,
    )
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--dataset", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("docs/figures"))
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    runs = load_runs(args.run_dir, args.dataset)
    fig_paired(runs, args.out / "paired-cases.png")
    fig_duplicates(runs, args.out / "concurrent-duplicates.png")
    fig_latency_cost(runs, args.out / "latency-cost.png")
    print(f"wrote 3 figures to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
