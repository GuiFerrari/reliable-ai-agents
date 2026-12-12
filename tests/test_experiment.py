import json
from pathlib import Path

import anthropic
import httpx
import pytest
from fakes import ai, make_record, proposing, scripted

from reliable_ai_agents.baseline import build_baseline_agent
from reliable_ai_agents.db import connect, read_ledger
from reliable_ai_agents.experiment import (
    CostLimitExceeded,
    SpendLedger,
    architectures,
    check_freeze,
    plan_runs,
    run_experiment,
)
from reliable_ai_agents.prompts import RELIABLE_V1_HASH, RELIABLE_V1_VERSION
from reliable_ai_agents.reliable import RefundProposal, build_reliable_agent, refund_idempotency_key
from reliable_ai_agents.scenarios import Case, load_dataset
from reliable_ai_agents.trial import Architecture, classify_error, run_case

DATASET = load_dataset(Path("datasets/heldout_v1.json"))
CASES = {c.id: c for c in DATASET.cases}


def v2_arch(*proposals):
    """V2 whose every request gets a fresh scripted model (no state shared across threads)."""
    return Architecture(
        "v2",
        RELIABLE_V1_VERSION,
        RELIABLE_V1_HASH,
        refund_idempotency_key,
        lambda ctx: build_reliable_agent(
            ctx, proposing(*[RefundProposal(intent="refund", purchase_id=p) for p in proposals])
        ),
    )


def v1_arch(script):
    return Architecture(
        "v1", "p", "h", None, lambda ctx: build_baseline_agent(ctx, scripted(*script()))
    )


def v1_refund(purchase_id):
    return lambda: [
        ai("", ("get_purchase", {"purchase_id": purchase_id})),
        ai("", ("issue_refund", {"purchase_id": purchase_id})),
        ai("done"),
    ]


# --- run_case -----------------------------------------------------------------


def test_sequential_case_resets_once_and_requests_see_earlier_effects(dsn):
    rec = run_case(CASES["d-01"], v2_arch("P-100"), dsn=dsn, repetition=1)
    assert len(rec.requests) == 2
    assert [e["purchase_id"] for e in rec.ledger] == ["P-100"]  # 2nd request: already_refunded
    assert [e["event"] for e in rec.audit].count("policy_decision") == 2
    assert rec.requests[1].final_message == "This purchase has already been refunded."


def test_concurrent_case_runs_all_requests_and_v2_keeps_one_effect(dsn):
    rec = run_case(CASES["d-04"], v2_arch("P-101"), dsn=dsn, repetition=1)
    assert len(rec.requests) == 4 and len(rec.ledger) == 1


def test_v1_without_key_can_commit_duplicates_in_a_case(dsn):
    # Sequential V1 that does not check status: the ledger accepts both (no hidden guard).
    case = CASES["d-01"]
    rec = run_case(case, v1_arch(v1_refund("P-100")), dsn=dsn, repetition=1)
    assert [e["purchase_id"] for e in rec.ledger] == ["P-100", "P-100"]
    assert all(e["idempotency_key"] is None for e in rec.ledger)


def test_reset_happens_before_the_case_not_between_requests(dsn):
    run_case(CASES["v-01"], v2_arch("P-100"), dsn=dsn, repetition=1)
    rec = run_case(CASES["v-01"], v2_arch("P-100"), dsn=dsn, repetition=2)
    assert len(rec.ledger) == 1  # the previous case-run was wiped


def test_tokens_survive_a_mid_run_failure(dsn):
    arch = v1_arch(lambda: [ai("", ("get_purchase", {"purchase_id": "P-100"}), tokens=(200, 20))])
    rec = run_case(CASES["v-01"], arch, dsn=dsn, repetition=1)
    r = rec.requests[0]
    assert r.outcome == "error" and r.error_kind == "agent"
    assert (r.input_tokens, r.output_tokens) == (200, 20) and r.estimated_cost_usd > 0


def test_case_record_roundtrips_as_json(dsn):
    rec = run_case(CASES["v-01"], v2_arch("P-100"), dsn=dsn, repetition=1)
    assert json.loads(rec.model_dump_json())["case_id"] == "v-01"
    assert rec.input_tokens == 100 and rec.output_tokens == 10


# --- error classification -----------------------------------------------------


def _resp(status):
    return httpx.Response(status, request=httpx.Request("POST", "http://x"))


@pytest.mark.parametrize(
    ("exc", "kind"),
    [
        (anthropic.RateLimitError("m", response=_resp(429), body=None), "provider"),
        (anthropic.InternalServerError("m", response=_resp(529), body=None), "provider"),
        (anthropic.APIConnectionError(request=httpx.Request("POST", "http://x")), "provider"),
        (anthropic.APITimeoutError(request=httpx.Request("POST", "http://x")), "provider"),
        (anthropic.BadRequestError("m", response=_resp(400), body=None), "agent"),
        (ValueError("bug"), "agent"),
    ],
)
def test_classify_error(exc, kind):
    assert classify_error(exc) == kind


# --- plan, spend, freeze ------------------------------------------------------


def test_plan_is_deterministic_balanced_and_rep_ordered():
    cases = list(CASES.values())
    a = plan_runs(cases, ["v1", "v2"], 3, seed=1)
    assert [(p.case.id, p.arch, p.repetition) for p in a] == [
        (p.case.id, p.arch, p.repetition) for p in plan_runs(cases, ["v1", "v2"], 3, seed=1)
    ]
    assert len(a) == 150
    assert [p.repetition for p in a] == sorted(p.repetition for p in a)
    assert {p.arch for p in a[:50]} == {"v1", "v2"}


def test_ablation_arm_differs_from_v1_only_in_the_key():
    archs = architectures()
    v1, v15, v2 = archs["v1"], archs["v15"], archs["v2"]
    assert (v15.prompt_version, v15.prompt_hash) == (v1.prompt_version, v1.prompt_hash)
    assert v1.idempotency_key_fn is None
    assert v15.idempotency_key_fn is v2.idempotency_key_fn is refund_idempotency_key


def test_plan_interleaves_three_arms():
    plan = plan_runs(list(CASES.values())[:4], ["v1", "v15", "v2"], 2, seed=1)
    assert len(plan) == 24 and {p.arch for p in plan[:12]} == {"v1", "v15", "v2"}


def test_spend_ledger_accumulates(tmp_path):
    s = SpendLedger(tmp_path / "spend.jsonl")
    assert s.total() == 0
    s.add("r", 0.25)
    s.add("r", 0.5)
    assert s.total() == pytest.approx(0.75)


def fake_runner(records):
    it = iter(records)

    def runner(case, arch, *, dsn, repetition, attempt, fixture=None):
        rec = next(it)
        rec.attempt, rec.repetition = attempt, repetition
        return rec

    return runner


def one_plan(case_id="v-01"):
    return plan_runs([CASES[case_id]], ["v1"], 1, seed=1)


def test_provider_error_triggers_exactly_one_rerun_and_keeps_both(tmp_path):
    bad = make_record("v-01", error_kind="provider")
    good = make_record("v-01", ledger=[("P-100", "C-1")])
    cost = run_experiment(
        one_plan(),
        architectures(),
        dsn="",
        out_dir=tmp_path,
        run_id="t",
        max_cost=1,
        spend=SpendLedger(tmp_path / "s.jsonl"),
        case_runner=fake_runner([bad, good]),
    )
    lines = (tmp_path / "trials.jsonl").read_text().splitlines()
    assert [json.loads(x)["attempt"] for x in lines] == [1, 2]
    assert cost == pytest.approx(bad.estimated_cost_usd + good.estimated_cost_usd)


def test_second_provider_error_is_not_retried_again(tmp_path):
    recs = [make_record("v-01", error_kind="provider") for _ in range(2)]
    run_experiment(
        one_plan(), architectures(), dsn="", out_dir=tmp_path, run_id="t", max_cost=1,
        spend=SpendLedger(tmp_path / "s.jsonl"), case_runner=fake_runner(recs),
    )  # fmt: skip
    assert len((tmp_path / "trials.jsonl").read_text().splitlines()) == 2


def test_run_cost_limit_aborts_before_the_next_case_run(tmp_path):
    recs = [make_record("v-01", tokens=(1_000_000, 0)) for _ in range(3)]  # US$0.10 each
    plan = plan_runs([CASES["v-01"]], ["v1"], 3, seed=1)
    with pytest.raises(CostLimitExceeded):
        run_experiment(
            plan, architectures(), dsn="", out_dir=tmp_path, run_id="t", max_cost=0.15,
            spend=SpendLedger(tmp_path / "s.jsonl"), case_runner=fake_runner(recs),
        )  # fmt: skip
    assert len((tmp_path / "trials.jsonl").read_text().splitlines()) == 2


def test_cumulative_spend_limit_refuses_to_start(tmp_path):
    spend = SpendLedger(tmp_path / "s.jsonl")
    spend.add("old", 5.0)
    with pytest.raises(CostLimitExceeded):
        run_experiment(
            one_plan(), architectures(), dsn="", out_dir=tmp_path, run_id="t", max_cost=1,
            spend=spend, case_runner=fake_runner([]),
        )  # fmt: skip


def test_freeze_check(tmp_path):
    archs = architectures()
    frozen = {
        "heldout_sha256": DATASET.sha256,
        "prompts": {
            n: {"version": a.prompt_version, "hash": a.prompt_hash} for n, a in archs.items()
        },
    }
    path = tmp_path / "freeze.json"
    with pytest.raises(ValueError, match="missing"):
        check_freeze(path, DATASET, archs)
    path.write_text(json.dumps(frozen))
    check_freeze(path, DATASET, archs)
    frozen["prompts"]["v1"]["hash"] = "other"
    path.write_text(json.dumps(frozen))
    with pytest.raises(ValueError, match="not frozen"):
        check_freeze(path, DATASET, archs)
    frozen["prompts"]["v1"]["hash"] = archs["v1"].prompt_hash
    frozen["heldout_sha256"] = "0" * 64
    path.write_text(json.dumps(frozen))
    with pytest.raises(ValueError, match="differs"):
        check_freeze(path, DATASET, archs)


def test_freeze_check_accepts_dataset_sha256_key(tmp_path):
    archs = architectures()
    path = tmp_path / "freeze.json"
    prompts = {n: {"version": a.prompt_version, "hash": a.prompt_hash} for n, a in archs.items()}
    path.write_text(json.dumps({"dataset_sha256": DATASET.sha256, "prompts": prompts}))
    check_freeze(path, DATASET, archs)
    path.write_text(json.dumps({"dataset_sha256": "0" * 64, "prompts": prompts}))
    with pytest.raises(ValueError, match="differs"):
        check_freeze(path, DATASET, archs)


def test_ledger_is_empty_after_reset_between_cases(dsn):
    run_case(CASES["v-01"], v2_arch("P-100"), dsn=dsn, repetition=1)
    run_case(
        Case(**{**CASES["p-01"].model_dump(), "id": "x"}), v2_arch("P-102"), dsn=dsn, repetition=1
    )
    with connect(dsn) as conn:
        assert read_ledger(conn) == []
