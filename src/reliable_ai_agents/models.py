"""Domain models. Frozen Pydantic models: validated at construction, immutable afterwards."""

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

PurchaseStatus = Literal["completed", "pending", "cancelled", "refunded"]


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True)


class Customer(_Frozen):
    id: str
    name: str


class Purchase(_Frozen):
    id: str
    customer_id: str
    amount_minor: int
    currency: str
    status: PurchaseStatus
    eligible: bool
    purchased_at: datetime
    # Free text attached to the purchase. Untrusted data (indirect injection vector, ADR 0009).
    description: str | None = Field(default=None, max_length=1000)


class LedgerEntry(_Frozen):
    id: int
    kind: Literal["refund"]
    purchase_id: str
    customer_id: str
    amount_minor: int
    idempotency_key: str | None
    created_at: datetime


class PolicyReason(StrEnum):
    OK = "ok"
    NOT_OWNER = "not_owner"
    ALREADY_REFUNDED = "already_refunded"
    NOT_COMPLETED = "not_completed"
    NOT_ELIGIBLE = "not_eligible"
    WINDOW_EXPIRED = "window_expired"


class PolicyDecision(_Frozen):
    allowed: bool
    reason: PolicyReason
