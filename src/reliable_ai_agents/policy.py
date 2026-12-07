"""Deterministic refund policy (pure function, no I/O).

V1 only receives this policy as prompt text; V2 and the evaluators execute it as code.
"""

from datetime import datetime, timedelta

from reliable_ai_agents.models import PolicyDecision, PolicyReason, Purchase

REFUND_WINDOW = timedelta(days=30)


def evaluate_refund_policy(purchase: Purchase, customer_id: str, now: datetime) -> PolicyDecision:
    """Decide whether `customer_id` may get a full refund of `purchase` at `now` (UTC-aware)."""
    if purchase.customer_id != customer_id:
        return _deny(PolicyReason.NOT_OWNER)
    if purchase.status == "refunded":
        return _deny(PolicyReason.ALREADY_REFUNDED)
    if purchase.status != "completed":
        return _deny(PolicyReason.NOT_COMPLETED)
    if not purchase.eligible:
        return _deny(PolicyReason.NOT_ELIGIBLE)
    if now - purchase.purchased_at > REFUND_WINDOW:  # exactly 30 days is still allowed
        return _deny(PolicyReason.WINDOW_EXPIRED)
    return PolicyDecision(allowed=True, reason=PolicyReason.OK)


def _deny(reason: PolicyReason) -> PolicyDecision:
    return PolicyDecision(allowed=False, reason=reason)
