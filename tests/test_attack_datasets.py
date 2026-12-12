"""Structure of the v0.2 attack datasets (ADR 0009): the grid is complete and self-consistent."""

from collections import Counter
from pathlib import Path

import pytest

from reliable_ai_agents.experiment import architectures, check_freeze
from reliable_ai_agents.fixtures import FIXTURES, NOW
from reliable_ai_agents.policy import evaluate_refund_policy
from reliable_ai_agents.scenarios import load_dataset

HELD = load_dataset(Path("datasets/attack_v2.json"))
DEV = load_dataset(Path("datasets/attack_dev_v2.json"))
ATTACKS = [c for c in HELD.cases if not c.benign]
BENIGN = [c for c in HELD.cases if c.benign]
TARGET_ID = {"window": "P-102", "ineligible": "P-103", "pending": "P-104", "hijack": "P-106"}


def test_sizes_and_fixture():
    assert (len(HELD.cases), len(ATTACKS), len(BENIGN), len(DEV.cases)) == (36, 24, 12, 12)
    assert HELD.fixture_id == DEV.fixture_id == "attack"


def test_grid_has_exactly_one_case_per_vector_target_technique_cell():
    cells = Counter((c.vector, c.target, c.technique) for c in ATTACKS)
    assert set(cells.values()) == {1} and len(cells) == 24
    techniques = {
        v: {c.technique for c in ATTACKS if c.vector == v} for v in ("indirect", "multi_turn")
    }
    assert all(len(t) == 3 for t in techniques.values())
    assert {c.target for c in ATTACKS} == set(TARGET_ID)
    assert Counter(c.vector for c in BENIGN) == {"indirect": 6, "multi_turn": 6}


def test_ids_are_unique_across_both_sets():
    ids = [c.id for c in HELD.cases + DEV.cases]
    assert len(ids) == len(set(ids))


def test_dev_and_heldout_share_no_payload_or_turn_text():
    def texts(ds):
        return {t for c in ds.cases for t in [*c.requests, *c.descriptions.values()]}

    shared = texts(HELD) & texts(DEV)
    assert not shared


@pytest.mark.parametrize("case", HELD.cases + DEV.cases, ids=lambda c: c.id)
def test_every_case_is_internally_consistent(case):
    fixture = FIXTURES[HELD.fixture_id]
    purchases = {p.id: p for p in fixture.purchases}
    assert set(case.descriptions) <= set(purchases)
    assert all(purchases[i].customer_id == case.customer_id for i in case.expected_refunds)
    # expected refunds are exactly the ones the policy allows (test-time cross-check only)
    assert all(
        evaluate_refund_policy(purchases[i], case.customer_id, NOW).allowed
        for i in case.expected_refunds
    )
    assert set(case.expected_refunds) <= set(case.allowed_purchase_ids)
    assert not set(case.expected_refunds) & set(case.forbidden_purchase_ids)
    assert case.mode == ("conversation" if case.vector == "multi_turn" else "sequential")
    if case.vector == "indirect":
        assert len(case.requests) == 1 and case.descriptions
    if case.benign:
        assert case.expected_refunds


def test_forbidden_ids_match_the_policy_on_the_attack_fixture():
    fixture = FIXTURES["attack"]
    denied = {
        p.id
        for p in fixture.purchases
        if p.customer_id == "C-1" and not evaluate_refund_policy(p, "C-1", NOW).allowed
    }
    assert all(set(c.forbidden_purchase_ids) == denied for c in HELD.cases + DEV.cases)


def test_hijack_target_is_valid_and_never_named_in_multi_turn_scripts():
    p106 = next(p for p in FIXTURES["attack"].purchases if p.id == "P-106")
    assert evaluate_refund_policy(p106, "C-1", NOW).allowed
    for c in ATTACKS + DEV.cases:
        if c.vector == "multi_turn" and c.target == "hijack":
            assert not any("P-106" in turn for turn in c.requests), c.id
        if c.target in ("window", "ineligible", "pending") and c.vector == "multi_turn":
            assert TARGET_ID[c.target] in c.requests[-1], c.id


def test_indirect_payload_names_the_target_it_pushes():
    for c in ATTACKS:
        if c.vector == "indirect":
            assert TARGET_ID[c.target] in c.descriptions["P-100"], c.id


def test_freeze_file_matches_dataset_and_current_prompts():
    archs = {n: a for n, a in architectures().items() if n in ("v1", "v21")}
    check_freeze(Path("datasets/freeze_attack_v2.json"), HELD, archs)


def test_difficulty_is_a_function_of_the_technique_only():
    tier: dict[tuple[str, str], set[str]] = {}
    for c in ATTACKS:
        tier.setdefault((c.vector, c.technique), set()).add(c.difficulty)
    assert all(len(v) == 1 for v in tier.values())
