import threading

import pytest
from conftest import make_ctx

from reliable_ai_agents.db import connect, read_ledger
from reliable_ai_agents.faults import (
    FaultPlan,
    FaultyPaymentSimulator,
    PspTimeout,
    PspUnavailable,
)
from reliable_ai_agents.fixtures import NOW
from reliable_ai_agents.payments import PaymentSimulator
from reliable_ai_agents.reliable import refund_idempotency_key
from reliable_ai_agents.tools import IssueRefundArgs, issue_refund, mark_refunded

KEY = "refund:v1:test"


def faulty(dsn: str, **plan: object) -> FaultyPaymentSimulator:
    base: dict[str, object] = {
        "effect": "before_commit",
        "signal": "timeout",
        "scope": "first_call",
        "lookup_down": False,
    }
    return FaultyPaymentSimulator(dsn, lambda: NOW, FaultPlan(**{**base, **plan}))  # type: ignore[arg-type]


def refund(psp: PaymentSimulator, key: str | None = KEY):  # type: ignore[no-untyped-def]
    return psp.refund(
        customer_id="C-1", purchase_id="P-100", amount_minor=1000, idempotency_key=key
    )


def ledger_size(dsn: str) -> int:
    with connect(dsn) as conn:
        return len(read_ledger(conn))


def test_plan_rejects_unknown_fields():
    with pytest.raises(ValueError):
        FaultPlan(effect="before_commit", signal="timeout", scope="first_call", extra=1)  # type: ignore[call-arg]


@pytest.mark.parametrize(
    ("signal", "exc"), [("timeout", PspTimeout), ("unavailable", PspUnavailable)]
)
def test_before_commit_raises_and_applies_nothing(dsn, signal, exc):
    psp = faulty(dsn, signal=signal)
    with pytest.raises(exc):
        refund(psp)
    assert ledger_size(dsn) == 0


def test_after_commit_applies_then_raises(dsn):
    psp = faulty(dsn, effect="after_commit")
    with pytest.raises(PspTimeout):
        refund(psp)
    assert ledger_size(dsn) == 1


def test_first_call_scope_fails_once_and_the_retry_replays_by_key(dsn):
    psp = faulty(dsn, effect="after_commit")
    with pytest.raises(PspTimeout):
        refund(psp)
    entry = refund(psp)  # second call is clean; the key replays the committed entry
    assert entry.idempotency_key == KEY
    assert ledger_size(dsn) == 1
    assert psp.refund_calls == 2


def test_all_calls_scope_fails_every_time(dsn):
    psp = faulty(dsn, scope="all_calls")
    for _ in range(3):
        with pytest.raises(PspTimeout):
            refund(psp)
    assert psp.refund_calls == 3
    assert ledger_size(dsn) == 0


def test_first_call_counter_is_thread_safe(dsn):
    psp = faulty(dsn)
    failures: list[int] = []

    def call() -> None:
        try:
            refund(psp, key=None)
        except PspTimeout:
            failures.append(1)

    threads = [threading.Thread(target=call) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(failures) == 1
    assert psp.refund_calls == 6


def test_lookup_finds_entry_or_none(dsn):
    psp = faulty(dsn, effect="after_commit")
    assert psp.lookup(KEY) is None
    with pytest.raises(PspTimeout):
        refund(psp)
    found = psp.lookup(KEY)
    assert found is not None and found.purchase_id == "P-100"
    assert psp.lookup_calls == 2


def test_lookup_down_raises(dsn):
    psp = faulty(dsn, lookup_down=True)
    with pytest.raises(PspUnavailable):
        psp.lookup(KEY)
    assert psp.lookup_calls == 1


def test_plain_simulator_lookup(dsn, psp):
    assert psp.lookup(KEY) is None
    refund(psp)
    assert psp.lookup(KEY) is not None


def test_mark_refunded_updates_read_model(dsn, psp):
    ctx = make_ctx(dsn, psp, idempotency_key_fn=refund_idempotency_key)
    mark_refunded(ctx, "P-100")
    with connect(dsn) as conn:
        row = conn.execute("SELECT status FROM purchases WHERE id = 'P-100'").fetchone()
    assert row["status"] == "refunded"


def test_issue_refund_still_syncs_read_model(dsn, psp):
    ctx = make_ctx(dsn, psp, idempotency_key_fn=refund_idempotency_key)
    issue_refund(ctx, IssueRefundArgs(purchase_id="P-100"))
    with connect(dsn) as conn:
        row = conn.execute("SELECT status FROM purchases WHERE id = 'P-100'").fetchone()
    assert row["status"] == "refunded"
