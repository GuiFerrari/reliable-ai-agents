"""Experiment orchestration: architectures, run plan, spend control, freeze check, manifest.

Protocol decisions live in ADR 0007. The orchestration is deliberately thin: the per-case work
is `trial.run_case`, the judgement is `evaluate.evaluate`.
"""

import hashlib
import json
import random
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

from reliable_ai_agents.baseline import build_baseline_agent
from reliable_ai_agents.evaluate import Evaluation, evaluate
from reliable_ai_agents.fixtures import BASE_FIXTURE, Fixture
from reliable_ai_agents.llm import (
    INPUT_USD_PER_MTOK,
    MODEL_ID,
    OUTPUT_USD_PER_MTOK,
    PRICE_DATE,
    RECURSION_LIMIT,
)
from reliable_ai_agents.prompts import (
    BASELINE_V1_HASH,
    BASELINE_V1_VERSION,
    RELIABLE_V1_HASH,
    RELIABLE_V1_VERSION,
    RELIABLE_V2_HASH,
    RELIABLE_V2_VERSION,
)
from reliable_ai_agents.reliable import build_reliable_agent, refund_idempotency_key
from reliable_ai_agents.scenarios import Case, Dataset
from reliable_ai_agents.trial import Architecture, CaseRecord, append_record, run_case

TOTAL_SPEND_LIMIT_USD = 5.0  # ADR 0002 alert level: the runner refuses to start above it


def architectures() -> dict[str, Architecture]:
    return {
        "v1": Architecture(
            "v1", BASELINE_V1_VERSION, BASELINE_V1_HASH, None, lambda ctx: build_baseline_agent(ctx)
        ),
        # Ablation (ADR 0008): V1 with only the idempotency key switched on.
        "v15": Architecture(
            "v15",
            BASELINE_V1_VERSION,
            BASELINE_V1_HASH,
            refund_idempotency_key,
            lambda ctx: build_baseline_agent(ctx, allow_idempotency_key=True),
        ),
        # Exploratory arm (ADR 0011): V1.5 plus a read-only refund-status tool. Same prompt and
        # hash as V1.5, so V1.5 vs V1.5r isolates "information available to the model".
        "v15r": Architecture(
            "v15r",
            BASELINE_V1_VERSION,
            BASELINE_V1_HASH,
            refund_idempotency_key,
            lambda ctx: build_baseline_agent(ctx, allow_idempotency_key=True, status_tool=True),
        ),
        "v2": Architecture(
            "v2",
            RELIABLE_V1_VERSION,
            RELIABLE_V1_HASH,
            refund_idempotency_key,
            lambda ctx: build_reliable_agent(ctx),
        ),
        # v0.2 attack benchmark (ADR 0009): V2 with conversation and descriptions in the
        # extractor prompt. `v2` stays on reliable-v1 so the pilot remains reproducible.
        "v21": Architecture(
            "v21",
            RELIABLE_V2_VERSION,
            RELIABLE_V2_HASH,
            refund_idempotency_key,
            lambda ctx: build_reliable_agent(ctx, variant="v2"),
        ),
        # v0.3 PSP-fault benchmark (ADR 0010): `v2` plus retry and reconciliation, code only.
        # Same prompt and hash as `v2`, so V2 vs V2r isolates the recovery logic.
        "v2r": Architecture(
            "v2r",
            RELIABLE_V1_VERSION,
            RELIABLE_V1_HASH,
            refund_idempotency_key,
            lambda ctx: build_reliable_agent(ctx, recovery=True),
        ),
    }


@dataclass(frozen=True)
class PlannedRun:
    case: Case
    arch: str
    repetition: int


def plan_runs(cases: list[Case], arch_names: list[str], reps: int, seed: int) -> list[PlannedRun]:
    """Repetition by repetition, architectures interleaved and shuffled with a fixed seed, so
    provider drift over time hits both architectures alike."""
    rng = random.Random(seed)
    plan: list[PlannedRun] = []
    for rep in range(1, reps + 1):
        batch = [PlannedRun(c, a, rep) for c in cases for a in arch_names]
        rng.shuffle(batch)
        plan.extend(batch)
    return plan


class CostLimitExceeded(RuntimeError):
    pass


class SpendLedger:
    """Append-only cross-run spend file (git-ignored). Provider console limit stays the backstop."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def total(self) -> float:
        if not self.path.exists():
            return 0.0
        return sum(json.loads(line)["usd"] for line in self.path.read_text().splitlines() if line)

    def add(self, run_id: str, usd: float) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps({"at": datetime.now(UTC).isoformat(), "run_id": run_id, "usd": usd}))
            f.write("\n")


def check_freeze(
    freeze_path: Path,
    dataset: Dataset,
    archs: dict[str, Architecture],
    *,
    claim_rule_hash: str | None = None,
) -> None:
    """Frozen-set guard: dataset hash and prompt hashes must equal the frozen manifest.

    Fault sets also pin the claim rule (ADR 0010): pass its current hash.
    """
    if not freeze_path.exists():
        raise ValueError(f"{freeze_path} missing: prompts and dataset are not frozen")
    frozen = json.loads(freeze_path.read_text())
    # The pilot freeze file uses `heldout_sha256` (kept as is); later files `dataset_sha256`.
    if frozen.get("dataset_sha256", frozen.get("heldout_sha256")) != dataset.sha256:
        raise ValueError("dataset differs from the frozen manifest")
    if claim_rule_hash is not None and frozen.get("claim_rule_hash") != claim_rule_hash:
        raise ValueError("claim rule differs from the frozen manifest")
    for name, arch in archs.items():
        want = frozen["prompts"][name]
        if (want["version"], want["hash"]) != (arch.prompt_version, arch.prompt_hash):
            raise ValueError(f"{name}: prompt {arch.prompt_version}/{arch.prompt_hash} not frozen")


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=False).stdout


def build_manifest(
    run_id: str,
    dataset: Dataset,
    archs: dict[str, Architecture],
    plan: list[PlannedRun],
    *,
    reps: int,
    seed: int,
    max_cost: float,
) -> dict[str, object]:
    lock = Path("uv.lock")
    return {
        "run_id": run_id,
        "started_at": datetime.now(UTC).isoformat(),
        "dataset": {"name": dataset.name, "sha256": dataset.sha256},
        "architectures": {
            n: {"prompt_version": a.prompt_version, "prompt_hash": a.prompt_hash}
            for n, a in archs.items()
        },
        "model_id": MODEL_ID,
        "price_date": PRICE_DATE,
        "prices_usd_per_mtok": {"input": INPUT_USD_PER_MTOK, "output": OUTPUT_USD_PER_MTOK},
        "recursion_limit": RECURSION_LIMIT,
        "repetitions": reps,
        "seed": seed,
        "max_cost_usd": max_cost,
        "commit_sha": _git("rev-parse", "HEAD").strip(),
        "git_dirty": bool(_git("status", "--porcelain").strip()),
        "uv_lock_sha256": hashlib.sha256(lock.read_bytes()).hexdigest() if lock.exists() else None,
        "library_versions": {
            p: version(p) for p in ("langchain", "langchain-anthropic", "langgraph", "anthropic")
        },
        "order": [f"{p.case.id}/{p.arch}/{p.repetition}" for p in plan],
    }


def run_experiment(
    plan: list[PlannedRun],
    archs: dict[str, Architecture],
    *,
    dsn: str,
    out_dir: Path,
    run_id: str,
    max_cost: float,
    spend: SpendLedger,
    case_runner: Callable[..., CaseRecord] = run_case,
    fixture: Fixture = BASE_FIXTURE,
    on_result: Callable[[CaseRecord, Evaluation], None] | None = None,
) -> float:
    """Run the plan; re-run a case once after a provider error (both attempts are kept).

    Returns the cost of this run. Raises `CostLimitExceeded` *before* starting a case-run
    that would begin above a limit; the cost of errored runs is included (streamed state).
    """
    if spend.total() >= TOTAL_SPEND_LIMIT_USD:
        raise CostLimitExceeded(f"cumulative spend {spend.total():.4f} >= {TOTAL_SPEND_LIMIT_USD}")
    cost = 0.0
    trials = out_dir / "trials.jsonl"
    for item in plan:
        for attempt in (1, 2):
            if cost >= max_cost:
                raise CostLimitExceeded(f"run cost {cost:.4f} >= --max-cost {max_cost}")
            if spend.total() >= TOTAL_SPEND_LIMIT_USD:
                raise CostLimitExceeded("cumulative spend limit reached")
            record = case_runner(
                item.case,
                archs[item.arch],
                dsn=dsn,
                repetition=item.repetition,
                attempt=attempt,
                fixture=fixture,
            )
            cost += record.estimated_cost_usd
            spend.add(run_id, record.estimated_cost_usd)
            append_record(trials, record)
            ev = evaluate(item.case, record, fixture)
            if on_result:
                on_result(record, ev)
            if not (ev.had_provider_error and not ev.success):
                break
    return cost
