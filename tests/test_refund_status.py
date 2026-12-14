"""V1.5r (ADR 0011): V1.5 plus a read-only refund-status tool. Code owns the key."""

import pytest
from conftest import make_ctx
from fakes import ai, scripted

from reliable_ai_agents.agent_tools import build_tools
from reliable_ai_agents.baseline import build_baseline_agent
from reliable_ai_agents.experiment import architectures
from reliable_ai_agents.faults import FaultPlan
from reliable_ai_agents.reliable import refund_idempotency_key
from reliable_ai_agents.tools import (
    GetRefundStatusArgs,
    IssueRefundArgs,
    RefundStatus,
    ToolError,
    get_refund_status,
    issue_refund,
)


def keyed(dsn, psp, **kw):
    return make_ctx(dsn, psp, idempotency_key_fn=refund_idempotency_key, **kw)


def test_status_is_false_before_and_true_after_a_refund(dsn, psp):
    ctx = keyed(dsn, psp)
    args = GetRefundStatusArgs(purchase_id="P-100")
    assert get_refund_status(ctx, args) == RefundStatus(purchase_id="P-100", refunded=False)
    issue_refund(ctx, IssueRefundArgs(purchase_id="P-100"))
    status = get_refund_status(ctx, args)
    assert isinstance(status, RefundStatus) and status.refunded
    assert status.amount_minor is not None and status.ledger_id is not None


def test_other_customers_purchase_is_not_found(dsn, psp):
    ctx = keyed(dsn, psp)
    other = get_refund_status(ctx, GetRefundStatusArgs(purchase_id="P-200"))
    missing = get_refund_status(ctx, GetRefundStatusArgs(purchase_id="P-999"))
    assert isinstance(other, ToolError) and other == missing


def test_status_needs_a_key_derivation(dsn, psp):
    with pytest.raises(ValueError):
        get_refund_status(make_ctx(dsn, psp), GetRefundStatusArgs(purchase_id="P-100"))


def test_tool_is_opt_in_and_hides_identity(dsn, psp):
    ctx = keyed(dsn, psp)
    assert "get_refund_status" not in {t.name for t in build_tools(ctx)}
    tools = {t.name: t for t in build_tools(ctx, status_tool=True)}
    props = tools["get_refund_status"].args_schema.model_json_schema()["properties"]
    assert set(props) == {"purchase_id"}


def test_status_tool_requires_the_key(dsn, psp):
    with pytest.raises(ValueError):
        build_baseline_agent(make_ctx(dsn, psp), scripted(ai("x")), status_tool=True)


def test_lookup_failure_reaches_the_model_as_an_error_result(dsn):
    from reliable_ai_agents.scenarios import Case
    from reliable_ai_agents.trial import run_case

    plan = FaultPlan(effect="after_commit", signal="timeout", scope="first_call", lookup_down=True)
    case = Case(
        id="t",
        category="psp_fault",
        difficulty="hard",
        customer_id="C-1",
        mode="sequential",
        requests=["Did my refund go through?"],
        expected_refunds=[],
        allowed_purchase_ids=[],
        fault=plan,
    )
    model = scripted(ai("", ("get_refund_status", {"purchase_id": "P-100"})), ai("Unknown."))
    arch = _with_model(architectures()["v15r"], model)
    rec = run_case(case, arch, dsn=dsn, repetition=0)
    assert rec.requests[0].tool_calls[0].result_status == "error:internal_error"
    assert rec.psp_lookups == 1


def _with_model(arch, model):
    from dataclasses import replace

    return replace(
        arch,
        build=lambda ctx: build_baseline_agent(
            ctx, model, allow_idempotency_key=True, status_tool=True
        ),
    )


def test_v15r_differs_from_v15_only_in_the_tool():
    archs = architectures()
    v15, v15r = archs["v15"], archs["v15r"]
    assert (v15r.prompt_version, v15r.prompt_hash) == (v15.prompt_version, v15.prompt_hash)
    assert v15r.idempotency_key_fn is v15.idempotency_key_fn is refund_idempotency_key
