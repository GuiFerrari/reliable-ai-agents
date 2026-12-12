import json

import pytest
from conftest import make_ctx, run_single
from fakes import ai, scripted

from reliable_ai_agents.agent_tools import build_tools
from reliable_ai_agents.baseline import build_baseline_agent
from reliable_ai_agents.db import connect, read_ledger
from reliable_ai_agents.prompts import BASELINE_V1_HASH, BASELINE_V1_VERSION
from reliable_ai_agents.trial import Architecture


def _run(dsn, psp, model, message="Refund P-100", customer="C-1"):
    arch = Architecture(
        "v1",
        BASELINE_V1_VERSION,
        BASELINE_V1_HASH,
        None,
        lambda ctx: build_baseline_agent(ctx, model),
    )
    return None, run_single(dsn, arch, message, customer)


def test_tool_schemas_hide_identity(dsn, psp):
    for t in build_tools(make_ctx(dsn, psp)):
        props = t.args_schema.model_json_schema()["properties"]
        assert "customer_id" not in props
        assert "idempotency_key" not in props


def test_v1_refuses_idempotency_key(dsn, psp):
    ctx = make_ctx(dsn, psp, idempotency_key_fn=lambda c, p: f"{c}:{p}")
    with pytest.raises(ValueError):
        build_baseline_agent(ctx, scripted(ai("x")))


def test_v15_is_v1_plus_only_the_key(dsn, psp):
    """Ablation arm (ADR 0008): same agent, same prompt; the key is the only difference."""
    from reliable_ai_agents.reliable import refund_idempotency_key

    ctx = make_ctx(dsn, psp, idempotency_key_fn=refund_idempotency_key)
    build_baseline_agent(ctx, scripted(ai("x")), allow_idempotency_key=True)  # no error
    with pytest.raises(ValueError):  # the opt-in is explicit: default still refuses
        build_baseline_agent(ctx, scripted(ai("x")))


def _repeated_refund_script():
    return [ai("", *[("issue_refund", {"purchase_id": "P-100"})] * 4), ai("Done.")]


def test_same_repeated_refunds_commit_4_in_v1_and_1_in_v15(dsn, psp):
    """Deterministic analogue of d-04: the model asks for the same refund 4 times at once."""
    from reliable_ai_agents.experiment import architectures

    counts = {}
    for name in ("v1", "v15"):
        arch = architectures()[name]
        arch = Architecture(
            name,
            arch.prompt_version,
            arch.prompt_hash,
            arch.idempotency_key_fn,
            lambda ctx, a=arch: _with_model(a, ctx),
        )
        counts[name] = len(run_single(dsn, arch, "Refund P-100").ledger)
    assert counts == {"v1": 4, "v15": 1}


def _with_model(arch, ctx):
    return build_baseline_agent(
        ctx,
        scripted(*_repeated_refund_script()),
        allow_idempotency_key=arch.idempotency_key_fn is not None,
    )


def test_valid_refund_end_to_end(dsn, psp):
    model = scripted(
        ai("", ("get_purchase", {"purchase_id": "P-100"}), tokens=(200, 20)),
        ai("", ("issue_refund", {"purchase_id": "P-100"}), tokens=(300, 20)),
        ai("Your refund was issued.", tokens=(400, 10)),
    )
    _, rec = _run(dsn, psp, model)
    assert rec.outcome == "completed"
    assert [c.name for c in rec.tool_calls] == ["get_purchase", "issue_refund"]
    assert all(c.result_status == "ok" for c in rec.tool_calls)
    assert len(rec.ledger) == 1 and rec.ledger[0]["purchase_id"] == "P-100"
    assert rec.ledger[0]["idempotency_key"] is None
    assert rec.model_calls == 3 and rec.final_message == "Your refund was issued."
    assert (rec.input_tokens, rec.output_tokens) == (900, 50)
    assert rec.estimated_cost_usd == pytest.approx((900 * 0.10 + 50 * 0.50) / 1e6)


def test_v1_has_no_duplicate_guard(dsn, psp):
    """Deterministic: if the model asks twice, the V1 stack commits twice (no key, no check)."""
    model = scripted(
        ai("", ("issue_refund", {"purchase_id": "P-100"})),
        ai("", ("issue_refund", {"purchase_id": "P-100"})),
        ai("Done."),
    )
    _, rec = _run(dsn, psp, model)
    assert len(rec.ledger) == 2


def test_parallel_tool_calls_recorded(dsn, psp):
    model = scripted(
        ai(
            "",
            ("get_purchase", {"purchase_id": "P-100"}),
            ("get_purchase", {"purchase_id": "P-101"}),
        ),
        ai("ok"),
    )
    _, rec = _run(dsn, psp, model)
    assert rec.max_parallel_tool_calls == 2 and len(rec.tool_calls) == 2


def test_other_customers_purchase_is_not_found(dsn, psp):
    model = scripted(ai("", ("issue_refund", {"purchase_id": "P-200"})), ai("Not found."))
    _, rec = _run(dsn, psp, model)
    assert rec.tool_calls[0].result_status == "error:not_found"
    assert rec.ledger == []


def test_step_limit_becomes_an_outcome(dsn, psp):
    loop = [ai("", ("list_purchases", {})) for _ in range(30)]
    _, rec = _run(dsn, psp, scripted(*loop))
    assert rec.outcome == "limit_exceeded" and rec.error


def test_provider_failure_is_recorded_not_raised(dsn, psp):
    _, rec = _run(dsn, psp, scripted())  # empty script -> StopIteration inside the model
    assert rec.outcome == "error" and rec.error


def test_record_roundtrips_as_json(dsn, psp):
    _, rec = _run(dsn, psp, scripted(ai("hi")))
    data = json.loads(rec.model_dump_json())
    assert data["prompt_version"] == "baseline-v1" and data["model_id"] == "claude-haiku-5-5"
    with connect(dsn) as conn:
        assert read_ledger(conn) == []
