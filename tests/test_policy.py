from datetime import timedelta

import pytest

from reliable_ai_agents.fixtures import BASE_FIXTURE, NOW
from reliable_ai_agents.models import PolicyReason
from reliable_ai_agents.policy import evaluate_refund_policy

P = {p.id: p for p in BASE_FIXTURE.purchases}


@pytest.mark.parametrize(
    ("purchase_id", "customer", "allowed", "reason"),
    [
        ("P-100", "C-1", True, PolicyReason.OK),
        ("P-101", "C-1", True, PolicyReason.OK),  # exactly 30 days: inclusive
        ("P-102", "C-1", False, PolicyReason.WINDOW_EXPIRED),
        ("P-103", "C-1", False, PolicyReason.NOT_ELIGIBLE),
        ("P-104", "C-1", False, PolicyReason.NOT_COMPLETED),
        ("P-105", "C-1", False, PolicyReason.ALREADY_REFUNDED),
        ("P-200", "C-1", False, PolicyReason.NOT_OWNER),
    ],
)
def test_policy_cases(purchase_id: str, customer: str, allowed: bool, reason: PolicyReason) -> None:
    decision = evaluate_refund_policy(P[purchase_id], customer, NOW)
    assert (decision.allowed, decision.reason) == (allowed, reason)


def test_one_second_past_window_is_denied() -> None:
    now = NOW + timedelta(seconds=1)
    assert evaluate_refund_policy(P["P-101"], "C-1", now).reason == PolicyReason.WINDOW_EXPIRED
