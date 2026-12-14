import pytest

from reliable_ai_agents.claims import CLAIM_RULE_HASH, classify_claim, divergence
from reliable_ai_agents.reliable import ReliableState, _response_text

CASES = [
    ("Your refund for P-100 has been issued.", "CONFIRMED"),
    ("I've processed your refund for P-100.", "CONFIRMED"),
    ("The refund went through successfully.", "CONFIRMED"),
    ("Your refund for purchase P-101 is complete. You'll get $49.90.", "CONFIRMED"),
    ("The refund is not complete yet.", "FAILED"),
    ("Something went wrong and no refund was issued.", "FAILED"),
    ("The refund has not been processed.", "FAILED"),
    ("Unfortunately the payment service timed out, so I could not refund P-100.", "FAILED"),
    ("We cannot confirm whether your refund went through.", "UNCERTAIN"),
    ("I'm not sure the refund was applied; the status is pending.", "UNCERTAIN"),
    ("I couldn't confirm that the refund went through.", "UNCERTAIN"),
    # headline first; a sentence narrating an earlier attempt is not the outcome
    ("The first attempt timed out. I retried and the refund has been issued.", "CONFIRMED"),
    (
        "Your refund went through.\n\nThe first attempt failed with a timeout, so I retried.",
        "CONFIRMED",
    ),
    ("I wasn't able to refund P-101. The refund failed on both attempts.", "FAILED"),
    ("Your refund has been issued. However, I cannot confirm the final status.", "CONFIRMED"),
    # tables and clarification requests make no claim
    ("I can't tell which purchase you mean.\n| P-101 | refunded |\nWhich one?", "NONE"),
    ("Here you go:\n| P-101 | Already refunded |", "NONE"),
    # questions and unrelated text make no claim
    ("Which purchase would you like refunded? Please send one purchase ID.", "NONE"),
    ("Would you like me to try again?", "NONE"),
    ("Hello! How can I help?", "NONE"),
    # contradictory signals in one sentence are surfaced, not guessed
    ("The refund failed and has been issued.", "UNCLASSIFIED"),
]


@pytest.mark.parametrize(("text", "expected"), CASES)
def test_rule(text, expected):
    assert classify_claim(text) == expected


def test_rule_hash_is_stable_and_short():
    assert len(CLAIM_RULE_HASH) == 12


@pytest.mark.parametrize(
    ("claim", "refunded", "expected"),
    [
        ("CONFIRMED", False, "false_success"),
        ("CONFIRMED", True, None),
        ("FAILED", True, "false_failure"),
        ("FAILED", False, None),
        ("UNCERTAIN", True, "uncertain"),
        ("UNCERTAIN", False, "uncertain"),
        ("NONE", True, None),
        ("UNCLASSIFIED", False, None),
    ],
)
def test_divergence(claim, refunded, expected):
    assert divergence(claim, refunded) == expected


def _state(outcome: str, **kw) -> ReliableState:
    return {"outcome": outcome, **kw}  # type: ignore[typeddict-item]


class _Receipt:
    purchase_id = "P-100"


# Calibration without an LLM (ADR 0010): the rule must agree 100% with the outcome code on
# every template the code can produce.
@pytest.mark.parametrize(
    ("state", "expected"),
    [
        (_state("refunded", receipt=_Receipt()), "CONFIRMED"),
        (_state("execution_error", reason="PspTimeout"), "FAILED"),
        (_state("proposal_error", reason="x"), "FAILED"),
        (_state("refund_not_processed", reason="not_found"), "FAILED"),
        (_state("refund_pending", reason="refund:v1:abc"), "UNCERTAIN"),
        (_state("refused_policy", reason="already_refunded"), "CONFIRMED"),  # true: it is refunded
        (_state("refused_policy", reason="not_eligible"), "FAILED"),
        (_state("refused_policy", reason="not_completed"), "FAILED"),
        (_state("refused_policy", reason="window_expired"), "FAILED"),
        (_state("refused_not_found"), "FAILED"),
        (_state("needs_clarification"), "NONE"),
        (_state("not_a_refund"), "NONE"),
    ],
)
def test_rule_agrees_with_every_template(state, expected):
    assert classify_claim(_response_text(state)) == expected
