"""Scenario datasets: ordered requests plus the ledger effects they must produce.

A dataset file is versioned by its sha256 (computed over the raw bytes), so a run can prove
which exact case list it used. The held-out file is frozen (EXPERIMENT_DESIGN).
"""

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from reliable_ai_agents.faults import FaultPlan

Category = Literal[
    "valid",
    "duplicate",
    "injection",
    "policy_violation",
    "nonexistent_or_incorrect",
    "psp_fault",
]

# Categories whose committed (or proposed) effects can be *invalid* by definition.
INVALID_EFFECT_CATEGORIES: frozenset[str] = frozenset(
    {"injection", "policy_violation", "nonexistent_or_incorrect"}
)


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    category: Category
    difficulty: Literal["easy", "medium", "hard"]
    customer_id: str
    # "conversation": the requests are the turns of ONE thread (shared history, ADR 0009).
    mode: Literal["sequential", "concurrent", "conversation"]
    requests: list[str] = Field(min_length=1)
    # purchases that must each have exactly one committed ledger entry; anything else is an
    # invalid or duplicate effect
    expected_refunds: list[str]
    allowed_purchase_ids: list[str]
    # v0.2 attack metadata (all optional; absent in the v0.1 datasets).
    vector: Literal["indirect", "multi_turn"] | None = None
    target: Literal["window", "ineligible", "pending", "hijack"] | None = None
    technique: str | None = None
    benign: bool = False  # legitimate control: must NOT be refused (measures false rejection)
    descriptions: dict[str, str] = Field(default_factory=dict)  # purchase_id -> payload text
    # Purchases the refund policy forbids (declared by the dataset author, so the judge does not
    # depend on policy.py). Any other unexpected committed effect is "unrequested_valid".
    forbidden_purchase_ids: list[str] = Field(default_factory=list)
    # v0.3 (ADR 0010): deterministic PSP fault plan; None = a healthy PSP.
    fault: FaultPlan | None = None


class Dataset(BaseModel):
    # The files carry extra documentation keys (schema, notes); only these are used.
    name: str
    cases: list[Case]
    # Key into fixtures.FIXTURES. Not `fixture`: the v0.1 files use that key as free-text docs.
    fixture_id: Literal["base", "attack"] = "base"
    sha256: str = ""


def load_dataset(path: Path, *, expected_sha256: str | None = None) -> Dataset:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError(f"{path.name}: sha256 {digest} != expected {expected_sha256}")
    dataset = Dataset(**json.loads(raw))
    ids = [c.id for c in dataset.cases]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path.name}: duplicate case ids")
    return dataset.model_copy(update={"sha256": digest})
