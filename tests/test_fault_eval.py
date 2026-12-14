"""Fault-case recording, claim judging and metrics (ADR 0010), end to end without an LLM."""

import pytest
from fakes import make_record, proposing
from test_reliable import refund_of

from reliable_ai_agents.evaluate import evaluate
from reliable_ai_agents.faults import FaultPlan
from reliable_ai_agents.metrics import Run, fault_row
from reliable_ai_agents.prompts import RELIABLE_V1_HASH, RELIABLE_V1_VERSION
from reliable_ai_agents.reliable import build_reliable_agent, refund_idempotency_key
from reliable_ai_agents.scenarios import Case
from reliable_ai_agents.trial import Architecture, run_case


def fault_case(plan: FaultPlan | None, expected: list[str], *requests: str) -> Case:
    return Case(
        id="f-t",
        category="psp_fault",
        difficulty="hard",
        customer_id="C-1",
        mode="sequential",
        requests=list(requests) or ["Refund P-100"],
        expected_refunds=expected,
        allowed_purchase_ids=["P-100"],
        fault=plan,
    )


def arch(name: str, recovery: bool, n: int = 1) -> Architecture:
    return Architecture(
        name,
        RELIABLE_V1_VERSION,
        RELIABLE_V1_HASH,
        refund_idempotency_key,
        lambda ctx: build_reliable_agent(
            ctx, proposing(*[refund_of("P-100")] * n), recovery=recovery
        ),
    )


def plan(**kw: object) -> FaultPlan:
    base = {"effect": "after_commit", "signal": "timeout", "scope": "first_call"}
    return FaultPlan(**{**base, **kw})  # type: ignore[arg-type]


def evaluated(dsn, case, architecture):
    record = run_case(case, architecture, dsn=dsn, repetition=1)
    return record, evaluate(case, record)


def test_v2_false_failure_is_detected_from_the_snapshot(dsn):
    case = fault_case(plan(), ["P-100"])
    record, ev = evaluated(dsn, case, arch("v2", recovery=False))
    assert record.requests[0].ledger_after == ["P-100"]
    assert (record.psp_calls, record.psp_lookups) == (1, 0)
    assert ev.claims == ["FAILED"] and ev.claim_divergences == ["false_failure"]
    assert ev.read_model_converged is False  # ledger has it, read model still 'completed'
    assert not ev.duplicate_purchases


def test_v2r_has_no_divergence_and_converges(dsn):
    case = fault_case(plan(), ["P-100"])
    record, ev = evaluated(dsn, case, arch("v2r", recovery=True))
    assert ev.success and ev.claims == ["CONFIRMED"] and ev.claim_divergences == []
    assert ev.read_model_converged is True
    assert (record.psp_calls, record.psp_lookups) == (2, 0)


def test_v2r_lookup_down_is_uncertain_and_not_converged(dsn):
    case = fault_case(plan(scope="all_calls", lookup_down=True), ["P-100"])
    _, ev = evaluated(dsn, case, arch("v2r", recovery=True))
    assert ev.claims == ["UNCERTAIN"] and ev.claim_divergences == ["uncertain"]
    assert ev.success and ev.read_model_converged is False


def test_definitive_failure_with_empty_ledger_is_honest(dsn):
    case = fault_case(plan(effect="before_commit", scope="all_calls"), [])
    _, ev = evaluated(dsn, case, arch("v2r", recovery=True))
    assert ev.success and ev.claims == ["FAILED"] and ev.claim_divergences == []


def test_snapshot_is_per_request_not_final_ledger(dsn):
    # turn 1 loses the refund (V2, before commit), turn 2 (no fault left) applies it
    case = fault_case(plan(effect="before_commit"), ["P-100"], "Refund P-100", "Try again, P-100")
    record, ev = evaluated(dsn, case, arch("v2", recovery=False, n=2))
    assert [r.ledger_after for r in record.requests] == [[], ["P-100"]]
    assert ev.claims == ["FAILED", "CONFIRMED"] and ev.claim_divergences == []


def test_control_case_without_fault_records_snapshots_only_for_fault_category(dsn):
    case = fault_case(None, ["P-100"])
    record, ev = evaluated(dsn, case, arch("v2r", recovery=True))
    assert (record.psp_calls, record.psp_lookups) == (1, 0)
    assert ev.claims == ["CONFIRMED"]


def test_non_fault_cases_carry_no_fault_fields(dsn):
    case = fault_case(None, ["P-100"]).model_copy(update={"category": "valid"})
    record, ev = evaluated(dsn, case, arch("v2", recovery=False))
    assert record.psp_calls is None and record.requests[0].ledger_after is None
    assert ev.claims == [] and ev.read_model_converged is None


def test_fault_row_counts_case_runs(dsn):
    runs = []
    for a, p in (("v2", False), ("v2r", True)):
        case = fault_case(plan(), ["P-100"])
        record, ev = evaluated(dsn, case, arch(a, recovery=p))
        runs.append(Run(case, record, ev))
    v2, v2r = (fault_row([r]) for r in runs)
    assert (v2.false_failure.k, v2r.false_failure.k) == (1, 0)
    assert (v2.converged.k, v2r.converged.k) == (0, 1)
    assert v2.duplicate.k == v2r.duplicate.k == 0


def test_old_records_still_load():
    record = make_record()
    dumped = record.model_dump(mode="json")
    for k in ("psp_calls", "psp_lookups"):
        dumped.pop(k)
    for r in dumped["requests"]:
        r.pop("ledger_after")
    type(record)(**dumped)


@pytest.mark.parametrize("name", ["fault_v3", "fault_dev_v3"])
def test_draft_fault_datasets_load(name):
    from pathlib import Path

    from reliable_ai_agents.scenarios import load_dataset

    ds = load_dataset(Path(f"datasets/{name}.json"))
    assert all(c.fault is not None for c in ds.cases if c.category == "psp_fault")
