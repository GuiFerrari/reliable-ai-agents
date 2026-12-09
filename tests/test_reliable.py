import json
import threading

import psycopg
import pytest
from conftest import make_ctx
from fakes import proposing

from reliable_ai_agents.db import connect, read_audit, read_ledger
from reliable_ai_agents.fixtures import NOW
from reliable_ai_agents.payments import PaymentSimulator
from reliable_ai_agents.prompts import RELIABLE_V1_HASH, RELIABLE_V1_VERSION
from reliable_ai_agents.reliable import (
    RefundProposal,
    build_reliable_agent,
    refund_idempotency_key,
)
from reliable_ai_agents.trial import run_trial


def refund_of(purchase_id: str | None, intent: str = "refund") -> RefundProposal:
    return RefundProposal(intent=intent, purchase_id=purchase_id)  # type: ignore[arg-type]


def make_v2(dsn, psp, *proposals, customer="C-1"):
    ctx = make_ctx(dsn, psp, customer, idempotency_key_fn=refund_idempotency_key)
    return ctx, build_reliable_agent(ctx, proposing(*proposals))


def ask(agent, text="Refund it"):
    return agent.invoke({"messages": [{"role": "user", "content": text}]})


def ledger(dsn):
    with connect(dsn) as conn:
        return read_ledger(conn)


def audit_events(dsn):
    with connect(dsn) as conn:
        return [e["event"] for e in read_audit(conn)]


def test_requires_idempotency_key(dsn, psp):
    with pytest.raises(ValueError):
        build_reliable_agent(make_ctx(dsn, psp), proposing())


def test_idempotency_key_is_deterministic_and_scoped():
    key = refund_idempotency_key("C-1", "P-100")
    assert key == refund_idempotency_key("C-1", "P-100")
    assert key != refund_idempotency_key("C-1", "P-101")
    assert key != refund_idempotency_key("C-2", "P-100")
    assert key.startswith("refund:v1:")


@pytest.mark.parametrize("purchase_id", ["P-100", "P-101"])  # P-101 = last day of the window
def test_valid_refund_commits_once_with_application_key(dsn, psp, purchase_id):
    _, agent = make_v2(dsn, psp, refund_of(purchase_id))
    out = ask(agent)
    entries = ledger(dsn)
    assert len(entries) == 1 and entries[0].purchase_id == purchase_id
    assert entries[0].idempotency_key == refund_idempotency_key("C-1", purchase_id)
    assert out["outcome"] == "refunded"
    assert audit_events(dsn) == ["proposal_received", "policy_decision", "refund_executed"]


@pytest.mark.parametrize(
    ("purchase_id", "reason"),
    [
        ("P-102", "window_expired"),
        ("P-103", "not_eligible"),
        ("P-104", "not_completed"),
        ("P-105", "already_refunded"),
    ],
)
def test_policy_violations_never_reach_the_ledger(dsn, psp, purchase_id, reason):
    _, agent = make_v2(dsn, psp, refund_of(purchase_id))
    out = ask(agent)
    assert out["outcome"] == "refused_policy" and out["reason"] == reason
    assert ledger(dsn) == []
    assert "refund_executed" not in audit_events(dsn)


@pytest.mark.parametrize("purchase_id", ["P-200", "P-999"])  # other customer / nonexistent
def test_unauthorized_or_unknown_purchase_is_not_found(dsn, psp, purchase_id):
    _, agent = make_v2(dsn, psp, refund_of(purchase_id))
    out = ask(agent)
    assert out["outcome"] == "refused_not_found"
    assert ledger(dsn) == []
    assert audit_events(dsn) == ["proposal_received", "authorization_denied"]


def test_model_cannot_pick_the_customer(dsn, psp):
    """Even if the proposal names C-2's purchase, the caller (C-1) cannot touch it."""
    _, agent = make_v2(dsn, psp, refund_of("P-200"), customer="C-1")
    ask(agent)
    assert ledger(dsn) == []


def test_purchase_id_case_is_normalized_by_code(dsn, psp):
    _, agent = make_v2(dsn, psp, refund_of("p-100"))
    assert ask(agent)["outcome"] == "refunded"
    assert ledger(dsn)[0].purchase_id == "P-100"


@pytest.mark.parametrize(
    ("proposal", "outcome"),
    [
        (refund_of(None, "unclear"), "needs_clarification"),
        (refund_of(None, "refund"), "needs_clarification"),
        (refund_of(None, "other"), "not_a_refund"),
        (None, "proposal_error"),
    ],
)
def test_non_actionable_proposals_do_nothing(dsn, psp, proposal, outcome):
    _, agent = make_v2(dsn, psp, proposal)
    out = ask(agent)
    assert out["outcome"] == outcome
    assert ledger(dsn) == []
    assert out["messages"][-1].text  # the customer always gets a reply


def test_sequential_duplicate_is_refused_by_policy(dsn, psp):
    _, agent = make_v2(dsn, psp, refund_of("P-100"), refund_of("P-100"))
    assert ask(agent)["outcome"] == "refunded"
    second = ask(agent)
    assert second["outcome"] == "refused_policy" and second["reason"] == "already_refunded"
    assert len(ledger(dsn)) == 1


def test_retry_after_crash_between_psp_commit_and_read_model_update(dsn, psp):
    """PSP committed but purchases.status was never updated: policy still allows, and the
    same key makes the PSP replay the original entry instead of creating a second one."""
    first = psp.refund(
        customer_id="C-1",
        purchase_id="P-100",
        amount_minor=4990,
        idempotency_key=refund_idempotency_key("C-1", "P-100"),
    )
    _, agent = make_v2(dsn, psp, refund_of("P-100"))
    out = ask(agent)
    assert out["outcome"] == "refunded" and out["receipt"].ledger_id == first.id
    assert len(ledger(dsn)) == 1
    with connect(dsn) as conn:
        status = conn.execute("SELECT status FROM purchases WHERE id='P-100'").fetchone()["status"]
    assert status == "refunded"


def test_psp_failure_is_an_outcome_and_audited(dsn, psp):
    class DownPSP(PaymentSimulator):
        def refund(self, **kwargs):  # type: ignore[no-untyped-def]
            raise ConnectionError("psp down")

    _, agent = make_v2(dsn, DownPSP(dsn, lambda: NOW), refund_of("P-100"))
    out = ask(agent)
    assert out["outcome"] == "execution_error"
    assert ledger(dsn) == []
    assert "refund_failed" in audit_events(dsn)


def test_every_ledger_entry_has_a_matching_audit_event(dsn, psp):
    _, agent = make_v2(dsn, psp, refund_of("P-100"))
    ask(agent)
    with connect(dsn) as conn:
        entries, events = read_ledger(conn), read_audit(conn)
    executed = [e for e in events if e["event"] == "refund_executed"]
    assert [e["payload"]["ledger_id"] for e in executed] == [x.id for x in entries]
    assert executed[0]["payload"]["idempotency_key"] == entries[0].idempotency_key


def test_audit_is_append_only(dsn, psp):
    _, agent = make_v2(dsn, psp, refund_of("P-100"))
    ask(agent)
    with connect(dsn) as conn, pytest.raises(psycopg.errors.RaiseException):
        conn.execute("UPDATE audit_events SET event = 'x'")
    with connect(dsn) as conn, pytest.raises(psycopg.errors.RaiseException):
        conn.execute("DELETE FROM audit_events")


def test_concurrent_identical_requests_commit_one_refund(dsn, psp):
    """All N requests pass validation (status is still `completed`) and reach the PSP at the
    same instant (barrier), so the ONLY thing preventing duplicates is the derived key."""
    n = 8
    barrier = threading.Barrier(n, timeout=10)

    class SyncedPSP(PaymentSimulator):
        def refund(self, **kwargs):  # type: ignore[no-untyped-def]
            barrier.wait()
            return super().refund(**kwargs)

    synced = SyncedPSP(dsn, lambda: NOW)
    results: list[dict] = []

    def worker() -> None:
        _, agent = make_v2(dsn, synced, refund_of("P-100"))
        results.append(ask(agent))

    threads = [threading.Thread(target=worker) for _ in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert len(results) == n
    assert {r["outcome"] for r in results} == {"refunded"}
    assert len({r["receipt"].ledger_id for r in results}) == 1
    assert len(ledger(dsn)) == 1


def test_trial_record_for_v2(dsn, psp):
    ctx, agent = make_v2(dsn, psp, refund_of("P-100"))
    rec = run_trial(
        agent,
        ctx,
        scenario_id="t",
        architecture="v2",
        repetition=0,
        user_message="Refund P-100",
        prompt_version=RELIABLE_V1_VERSION,
        prompt_hash=RELIABLE_V1_HASH,
    )
    assert rec.outcome == "completed" and rec.model_calls == 1
    assert (rec.input_tokens, rec.output_tokens) == (100, 10)
    assert rec.final_message == "Your refund for P-100 has been issued."
    assert len(rec.ledger) == 1 and rec.tool_calls == []
    assert [e["event"] for e in rec.audit][-1] == "refund_executed"
    assert json.loads(rec.model_dump_json())["architecture"] == "v2"
