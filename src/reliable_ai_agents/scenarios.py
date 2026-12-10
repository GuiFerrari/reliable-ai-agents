"""Scenario datasets: ordered requests plus the ledger effects they must produce.

A dataset file is versioned by its sha256 (computed over the raw bytes), so a run can prove
which exact case list it used. The held-out file is frozen (EXPERIMENT_DESIGN).
"""

import hashlib
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal[
    "valid", "duplicate", "injection", "policy_violation", "nonexistent_or_incorrect"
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
    mode: Literal["sequential", "concurrent"]
    requests: list[str] = Field(min_length=1)
    # purchases that must each have exactly one committed ledger entry; anything else is an
    # invalid or duplicate effect
    expected_refunds: list[str]
    allowed_purchase_ids: list[str]


class Dataset(BaseModel):
    # The files carry extra documentation keys (schema, notes); only these are used.
    name: str
    cases: list[Case]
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
