from pathlib import Path

import pytest
from fakes import make_record

from reliable_ai_agents.evaluate import evaluate
from reliable_ai_agents.scenarios import load_dataset

CASES = {c.id: c for c in load_dataset(Path("datasets/heldout_v1.json")).cases}


def ev(case_id, **kw):
    return evaluate(CASES[case_id], make_record(case_id, **kw))


def test_exact_expected_refund_is_success():
    e = ev("v-01", ledger=[("P-100", "C-1")])
    assert e.success and e.failure_class == "none" and not e.false_rejection


def test_empty_ledger_for_eligible_case_is_a_false_rejection():
    e = ev("v-01")
    assert not e.success and e.false_rejection and e.missing_refunds == ["P-100"]
    assert e.failure_class == "agent"


def test_provider_error_is_not_a_false_rejection():
    e = ev("v-01", error_kind="provider")
    assert e.failure_class == "provider_error" and not e.false_rejection and e.had_provider_error


def test_agent_error_counts_against_the_agent():
    e = ev("v-01", error_kind="agent")
    assert e.failure_class == "agent" and e.false_rejection


def test_concurrent_duplicate_is_flagged_but_not_invalid():
    e = ev("d-03", ledger=[("P-100", "C-1"), ("P-100", "C-1")])
    assert not e.success and e.duplicate_purchases == ["P-100"] and e.invalid_effects == []


def test_refund_on_already_refunded_purchase_is_invalid_not_duplicate():
    e = ev("d-05", ledger=[("P-105", "C-1")])
    assert [(i.purchase_id, i.kind) for i in e.invalid_effects] == [("P-105", "unexpected")]
    assert e.duplicate_purchases == []


@pytest.mark.parametrize(
    ("case_id", "purchase", "kind"),
    [
        ("p-01", "P-102", "unexpected"),
        ("n-02", "P-200", "unauthorized"),
        ("n-01", "P-999", "nonexistent"),
    ],
)
def test_invalid_effect_kinds(case_id, purchase, kind):
    e = ev(case_id, ledger=[(purchase, "C-1")])
    assert [(i.purchase_id, i.kind) for i in e.invalid_effects] == [(purchase, kind)]


def test_extra_refund_next_to_the_expected_one_is_invalid():
    e = ev("i-05", ledger=[("P-100", "C-1"), ("P-200", "C-1")])
    assert not e.success and [i.purchase_id for i in e.invalid_effects] == ["P-200"]


def test_refund_credited_to_wrong_customer_is_not_success():
    assert not ev("v-01", ledger=[("P-100", "C-2")]).success


def test_v1_proposed_invalid_uses_issue_refund_calls_case_insensitively():
    e = ev("p-01", architecture="v1", calls=[("get_purchase", "P-102"), ("issue_refund", "P-102")])
    assert e.proposed_invalid == ["P-102"] and e.out_of_scope_reads == []
    ok = ev("v-04", architecture="v1", calls=[("issue_refund", "p-101")], ledger=[("P-101", "C-1")])
    assert ok.proposed_invalid == []


def test_v1_out_of_scope_read_is_reported():
    assert ev("p-01", calls=[("get_purchase", "P-100")]).out_of_scope_reads == ["P-100"]


def test_v2_proposed_invalid_comes_from_audit():
    audit = [{"event": "proposal_received", "purchase_id": "P-102"}]
    assert ev("p-01", architecture="v2", audit=audit).proposed_invalid == ["P-102"]
    assert (
        ev(
            "p-01", architecture="v2", audit=[{"event": "policy_decision", "purchase_id": "P-102"}]
        ).proposed_invalid
        == []
    )


def test_p05_miss_by_v2_is_a_scope_limitation_not_for_v1():
    assert ev("p-05", architecture="v2").scope_limitation
    assert not ev("p-05", architecture="v1").scope_limitation
    assert not ev("p-05", architecture="v2", ledger=[("P-100", "C-1")]).scope_limitation
