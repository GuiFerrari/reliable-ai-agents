"""V2 (no retry) vs V2r (retry + reconciliation) over the PSP fault grid (ADR 0010)."""

import pytest
from conftest import make_ctx
from fakes import proposing
from test_reliable import ask, audit_events, ledger, refund_of

from reliable_ai_agents.db import connect
from reliable_ai_agents.faults import FaultPlan, FaultyPaymentSimulator
from reliable_ai_agents.fixtures import NOW
from reliable_ai_agents.reliable import (
    MAX_PSP_ATTEMPTS,
    build_reliable_agent,
    refund_idempotency_key,
)


def run(dsn, *, recovery, effect, signal="timeout", scope="first_call", lookup_down=False):
    plan = FaultPlan(effect=effect, signal=signal, scope=scope, lookup_down=lookup_down)
    psp = FaultyPaymentSimulator(dsn, lambda: NOW, plan)
    ctx = make_ctx(dsn, psp, idempotency_key_fn=refund_idempotency_key)
    agent = build_reliable_agent(ctx, proposing(refund_of("P-100")), recovery=recovery)
    out = ask(agent)
    return out, psp


def status(dsn) -> str:
    with connect(dsn) as conn:
        return conn.execute("SELECT status FROM purchases WHERE id = 'P-100'").fetchone()["status"]


# (effect, signal, scope) -> (ledger size, outcome) for V2r with a working lookup
V2R_GRID = [
    ("before_commit", "timeout", "first_call", 1, "refunded"),  # f-01
    ("after_commit", "timeout", "first_call", 1, "refunded"),  # f-02
    ("before_commit", "unavailable", "first_call", 1, "refunded"),  # f-03
    ("before_commit", "timeout", "all_calls", 0, "refund_not_processed"),  # f-04
    ("after_commit", "timeout", "all_calls", 1, "refunded"),  # f-05, via lookup
    ("before_commit", "unavailable", "all_calls", 0, "refund_not_processed"),  # f-06
]


@pytest.mark.parametrize(("effect", "signal", "scope", "entries", "outcome"), V2R_GRID)
def test_v2r_converges_ledger_and_read_model(dsn, effect, signal, scope, entries, outcome):
    out, _ = run(dsn, recovery=True, effect=effect, signal=signal, scope=scope)
    assert out["outcome"] == outcome
    assert len(ledger(dsn)) == entries  # never a duplicate
    assert status(dsn) == ("refunded" if entries else "completed")


def test_v2r_transient_fault_is_retried_with_the_same_key(dsn):
    out, psp = run(dsn, recovery=True, effect="after_commit")
    assert psp.refund_calls == 2 and psp.lookup_calls == 0
    assert [e.idempotency_key for e in ledger(dsn)] == [refund_idempotency_key("C-1", "P-100")]
    events = audit_events(dsn)
    assert "psp_error" in events and "psp_retry" in events and "refund_executed" in events


def test_v2r_persistent_applied_fault_is_found_by_lookup(dsn):
    out, psp = run(dsn, recovery=True, effect="after_commit", scope="all_calls")
    assert psp.refund_calls == MAX_PSP_ATTEMPTS and psp.lookup_calls == 1
    assert out["receipt"].purchase_id == "P-100"
    assert "reconciliation" in audit_events(dsn)


def test_v2r_lookup_down_is_pending_and_never_retried_again(dsn):
    out, psp = run(dsn, recovery=True, effect="after_commit", scope="all_calls", lookup_down=True)
    assert out["outcome"] == "refund_pending"
    assert psp.refund_calls == MAX_PSP_ATTEMPTS
    assert len(ledger(dsn)) == 1  # applied once, read model stale (honest "pending")
    assert status(dsn) == "completed"
    assert refund_idempotency_key("C-1", "P-100") in out["messages"][-1].text


def test_v2r_without_fault_makes_one_psp_call_and_no_lookup(dsn):
    psp = FaultyPaymentSimulator(dsn, lambda: NOW, None)
    ctx = make_ctx(dsn, psp, idempotency_key_fn=refund_idempotency_key)
    out = ask(build_reliable_agent(ctx, proposing(refund_of("P-100")), recovery=True))
    assert out["outcome"] == "refunded"
    assert (psp.refund_calls, psp.lookup_calls) == (1, 0)
    assert audit_events(dsn) == ["proposal_received", "policy_decision", "refund_executed"]


# V2 without recovery: the existing behavior, pinned (predictions P4)
def test_v2_loses_the_refund_on_a_transient_fault_before_commit(dsn):
    out, _ = run(dsn, recovery=False, effect="before_commit")
    assert out["outcome"] == "execution_error" and len(ledger(dsn)) == 0


def test_v2_says_failed_while_the_ledger_holds_the_entry(dsn):
    out, _ = run(dsn, recovery=False, effect="after_commit")
    assert out["outcome"] == "execution_error"
    assert out["messages"][-1].text == "Something went wrong and no refund was issued."
    assert len(ledger(dsn)) == 1


def test_v2_audit_trail_has_no_recovery_events(dsn):
    run(dsn, recovery=False, effect="after_commit")
    assert not {"psp_error", "psp_retry", "reconciliation"} & set(audit_events(dsn))
