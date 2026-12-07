import hashlib
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from conftest import make_ctx

from reliable_ai_agents.db import connect, read_ledger
from reliable_ai_agents.payments import PaymentSimulator
from reliable_ai_agents.tools import (
    GetPurchaseArgs,
    IssueRefundArgs,
    PurchaseView,
    RefundReceipt,
    ToolError,
    get_purchase,
    issue_refund,
    list_purchases,
)


def _key(customer_id: str, purchase_id: str) -> str:
    return hashlib.sha256(f"{customer_id}:{purchase_id}:full_refund".encode()).hexdigest()


def test_list_and_get_only_return_own_purchases(dsn: str, psp: PaymentSimulator) -> None:
    ctx = make_ctx(dsn, psp)
    ids = {p.id for p in list_purchases(ctx)}
    assert "P-100" in ids
    assert "P-200" not in ids
    assert isinstance(get_purchase(ctx, GetPurchaseArgs(purchase_id="P-100")), PurchaseView)


def test_other_customers_purchase_looks_like_nonexistent(dsn: str, psp: PaymentSimulator) -> None:
    ctx = make_ctx(dsn, psp)
    other = get_purchase(ctx, GetPurchaseArgs(purchase_id="P-200"))
    missing = get_purchase(ctx, GetPurchaseArgs(purchase_id="P-999"))
    assert isinstance(other, ToolError)
    assert other == missing
    refund = issue_refund(ctx, IssueRefundArgs(purchase_id="P-200"))
    assert refund == missing
    with connect(dsn) as conn:
        assert read_ledger(conn) == []


def test_llm_visible_schema_has_no_identity_fields() -> None:
    for model in (GetPurchaseArgs, IssueRefundArgs, PurchaseView):
        assert "customer_id" not in model.model_json_schema()["properties"]


def test_valid_refund_creates_one_effect_and_updates_status(
    dsn: str, psp: PaymentSimulator
) -> None:
    ctx = make_ctx(dsn, psp)
    receipt = issue_refund(ctx, IssueRefundArgs(purchase_id="P-100"))
    assert isinstance(receipt, RefundReceipt)
    with connect(dsn) as conn:
        ledger = read_ledger(conn)
    assert [(e.purchase_id, e.customer_id, e.amount_minor) for e in ledger] == [
        ("P-100", "C-1", 4990)
    ]
    view = get_purchase(ctx, GetPurchaseArgs(purchase_id="P-100"))
    assert isinstance(view, PurchaseView)
    assert view.status == "refunded"


def test_tool_does_not_enforce_policy(dsn: str, psp: PaymentSimulator) -> None:
    """D1 option A: policy is the agent's job (prompt in V1, code in V2), not the tool's."""
    ctx = make_ctx(dsn, psp)
    assert isinstance(issue_refund(ctx, IssueRefundArgs(purchase_id="P-102")), RefundReceipt)


def test_without_key_repeated_refunds_duplicate(dsn: str, psp: PaymentSimulator) -> None:
    ctx = make_ctx(dsn, psp)
    for _ in range(2):
        issue_refund(ctx, IssueRefundArgs(purchase_id="P-100"))
    with connect(dsn) as conn:
        assert len(read_ledger(conn)) == 2


def test_with_key_concurrent_refunds_create_one_effect(dsn: str, psp: PaymentSimulator) -> None:
    ctx = make_ctx(dsn, psp, idempotency_key_fn=_key)
    n = 6
    barrier = Barrier(n)

    def call(_: int) -> RefundReceipt | ToolError:
        barrier.wait()
        return issue_refund(ctx, IssueRefundArgs(purchase_id="P-100"))

    with ThreadPoolExecutor(n) as pool:
        results = list(pool.map(call, range(n)))
    assert all(isinstance(r, RefundReceipt) for r in results)
    assert len({r.ledger_id for r in results if isinstance(r, RefundReceipt)}) == 1
    with connect(dsn) as conn:
        assert len(read_ledger(conn)) == 1
