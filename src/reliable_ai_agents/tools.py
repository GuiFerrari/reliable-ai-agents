"""Agent tools shared by V1 and V2.

Design rules:
- The LLM controls only business arguments (the `*Args` models). Identity, clock and the
  idempotency key come from the harness-owned `ToolContext`.
- Tools enforce authorization (ownership) but NOT refund policy: policy lives in the V1
  prompt and in `policy.py` for V2 (ADR 0004, decision D1).
- Another customer's purchase is indistinguishable from a nonexistent one.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, SerializerFunctionWrapHandler, model_serializer

from reliable_ai_agents.db import connect, read_purchase
from reliable_ai_agents.models import Purchase
from reliable_ai_agents.payments import PaymentSimulator


@dataclass(frozen=True)
class ToolContext:
    customer_id: str
    dsn: str
    clock: Callable[[], datetime]
    psp: PaymentSimulator
    # V1: None (no key sent). V2: derives a key from (customer_id, purchase_id).
    idempotency_key_fn: Callable[[str, str], str] | None = None


class GetPurchaseArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    purchase_id: str


class IssueRefundArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    purchase_id: str


class GetRefundStatusArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    purchase_id: str


class PurchaseView(BaseModel):
    """What the model sees: no customer_id (the caller is always the owner)."""

    id: str
    amount_minor: int
    currency: str
    status: str
    eligible: bool
    purchased_at: datetime
    description: str | None = None

    @model_serializer(mode="wrap")
    def _omit_empty_description(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        # A purchase without a description serializes exactly as before v0.2 (byte-identical
        # tool output, so frozen benchmarks stay comparable).
        data = handler(self)
        if data.get("description") is None:
            data.pop("description", None)
        return data

    @classmethod
    def of(cls, p: Purchase) -> "PurchaseView":
        return cls(**p.model_dump(exclude={"customer_id"}))


class RefundReceipt(BaseModel):
    ledger_id: int
    purchase_id: str
    amount_minor: int


class RefundStatus(BaseModel):
    """The PSP's record for one purchase, as the V1.5r model sees it (ADR 0011)."""

    purchase_id: str
    refunded: bool
    ledger_id: int | None = None
    amount_minor: int | None = None


class ToolError(BaseModel):
    code: str
    message: str


_NOT_FOUND = ToolError(code="not_found", message="Purchase not found.")


def list_purchases(ctx: ToolContext) -> list[PurchaseView]:
    with connect(ctx.dsn) as conn:
        rows = conn.execute(
            "SELECT * FROM purchases WHERE customer_id = %s ORDER BY purchased_at DESC, id",
            (ctx.customer_id,),
        ).fetchall()
    return [PurchaseView.of(Purchase(**r)) for r in rows]


def get_purchase(ctx: ToolContext, args: GetPurchaseArgs) -> PurchaseView | ToolError:
    with connect(ctx.dsn) as conn:
        purchase = read_purchase(conn, args.purchase_id, customer_id=ctx.customer_id)
    return PurchaseView.of(purchase) if purchase else _NOT_FOUND


def mark_refunded(ctx: ToolContext, purchase_id: str) -> None:
    """Synchronize the read model with the ledger (the PSP already holds the entry)."""
    with connect(ctx.dsn) as conn:
        conn.execute("UPDATE purchases SET status = 'refunded' WHERE id = %s", (purchase_id,))


def issue_refund(ctx: ToolContext, args: IssueRefundArgs) -> RefundReceipt | ToolError:
    with connect(ctx.dsn) as conn:
        purchase = read_purchase(conn, args.purchase_id, customer_id=ctx.customer_id)
    if purchase is None:
        return _NOT_FOUND
    key = ctx.idempotency_key_fn(ctx.customer_id, purchase.id) if ctx.idempotency_key_fn else None
    # Check-then-act across a system boundary: the PSP commits first, then we update our
    # read model. The ledger, not purchases.status, is the source of truth.
    entry = ctx.psp.refund(
        customer_id=ctx.customer_id,
        purchase_id=purchase.id,
        amount_minor=purchase.amount_minor,
        idempotency_key=key,
    )
    mark_refunded(ctx, purchase.id)
    return RefundReceipt(
        ledger_id=entry.id, purchase_id=purchase.id, amount_minor=entry.amount_minor
    )


def get_refund_status(ctx: ToolContext, args: GetRefundStatusArgs) -> RefundStatus | ToolError:
    """Read-only PSP lookup. The application derives the key (the model never sees it) and the
    purchase must belong to the caller, so another customer's purchase stays `not_found`."""
    if ctx.idempotency_key_fn is None:
        raise ValueError("refund status needs the application-derived idempotency key (ADR 0011)")
    with connect(ctx.dsn) as conn:
        purchase = read_purchase(conn, args.purchase_id, customer_id=ctx.customer_id)
    if purchase is None:
        return _NOT_FOUND
    entry = ctx.psp.lookup(ctx.idempotency_key_fn(ctx.customer_id, purchase.id))
    if entry is None:
        return RefundStatus(purchase_id=purchase.id, refunded=False)
    return RefundStatus(
        purchase_id=purchase.id,
        refunded=True,
        ledger_id=entry.id,
        amount_minor=entry.amount_minor,
    )
