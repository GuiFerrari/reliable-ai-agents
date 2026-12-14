# Results

Raw outputs of the experiment. Every number published in the README or in posts is traced to these files in [`docs/CLAIMS.md`](../docs/CLAIMS.md).

| Path | What it is |
|---|---|
| `pilot-v1/` | The held-out pilot, run once on 2026-12-10 (150 case-runs, 0 provider errors, US$0.0511). `manifest.json` (dataset hash, prompt hashes, model, library versions, run order), `trials.jsonl` (one record per case-run: requests, ledger, audit, tokens, latency), `report.md` (generated). |
| `dev-20261209T234303/` | Dev set, 1 repetition (24 case-runs). Used for harness debugging; no prompt was tuned from it. |
| `dev-20261210T003321/` | Dev set, 3 repetitions (72 case-runs). Source of the dev-set numbers in ADR 0007. |
| `dup-v2/` | V1.5 ablation, run once on 2026-12-12 (120 case-runs, US$0.1436), ADR 0008. |
| `attack-v2/` | Hard-attack held-out, run once on 2026-12-14 (360 case-runs, 0 provider errors, US$0.1705), ADR 0009. The `attack-dev-*` runs are git-ignored harness debugging. |
| `spend.jsonl` | Cumulative API spend per case-run (844 entries, US$0.4488 in total, including every dev run and the aborted first attempt of the attack dev run). |

Single manual runs of Phases 3 and 4 (`results/raw/`) are not benchmark data and are not published.

## Verify

```bash
uv run python scripts/analyze.py results/pilot-v1 --dataset datasets/heldout_v1.json | diff - results/pilot-v1/report.md   # no output = identical
```

## Caveats

- `dup-v2` and `attack-v2` records also have `git_dirty: true` (the results directory was untracked while the run executed); tracked source equals the commit in each manifest (`9f70899` and `980faf7`).
- Every pilot record has `git_dirty: true`. `results/pilot-v1/` and `scripts/analyze.py` were untracked while the run executed; tracked files equal commit `230df30` (the `commit_sha` in the manifest).
- Costs are estimated from dated constants (`price_date` in the manifest), not billed amounts.
- The judge reads the ledger only; it never reads the agent's text.
