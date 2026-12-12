"""Scripted chat model: deterministic stand-in for the LLM provider (no network)."""

from collections.abc import Iterator

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda


class ScriptedModel(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):  # type: ignore[no-untyped-def]
        return self


def ai(content: str = "", *tool_calls: tuple[str, dict], tokens: tuple[int, int] = (100, 10)):
    return AIMessage(
        content=content,
        tool_calls=[
            {"name": n, "args": a, "id": f"call_{i}_{n}"} for i, (n, a) in enumerate(tool_calls)
        ],
        usage_metadata={
            "input_tokens": tokens[0],
            "output_tokens": tokens[1],
            "total_tokens": sum(tokens),
        },
    )


def scripted(*messages: AIMessage) -> ScriptedModel:
    it: Iterator[AIMessage] = iter(messages)
    return ScriptedModel(messages=it)


class ScriptedProposer(ScriptedModel):
    """Fake for `with_structured_output(..., include_raw=True)`: yields scripted proposals.

    A `None` proposal simulates an unparseable model response.
    """

    proposals: list = []  # noqa: RUF012 - set at construction, consumed in order
    tokens: tuple[int, int] = (100, 10)
    seen: list = []  # noqa: RUF012 - every prompt the extractor received (system, user)

    def with_structured_output(self, schema, **kwargs):  # type: ignore[no-untyped-def]
        queue = iter(self.proposals)

        def call(prompt: object) -> dict:
            self.seen.append(prompt)
            proposal = next(queue)
            return {
                "raw": ai("", tokens=self.tokens),
                "parsed": proposal,
                "parsing_error": None if proposal else ValueError("unparseable"),
            }

        return RunnableLambda(call)


def proposing(*proposals, tokens: tuple[int, int] = (100, 10)) -> ScriptedProposer:
    return ScriptedProposer(messages=iter([]), proposals=list(proposals), tokens=tokens)


def make_record(
    case_id: str = "v-01",
    architecture: str = "v1",
    *,
    ledger: list[tuple[str, str]] | tuple = (),
    audit: list[dict] | tuple = (),
    calls: list[tuple[str, str]] | tuple = (),
    error_kind: str | None = None,
    repetition: int = 1,
    attempt: int = 1,
    duration_ms: int = 100,
    tokens: tuple[int, int] = (100, 10),
):
    """Hand-built CaseRecord for evaluator/metric tests. ledger: (purchase_id, customer_id)."""
    from datetime import UTC, datetime

    from reliable_ai_agents.trial import CaseRecord, RequestRecord, ToolCallRecord

    request = RequestRecord(
        index=0,
        user_message="x",
        outcome="error" if error_kind else "completed",
        error="boom" if error_kind else None,
        error_kind=error_kind,  # type: ignore[arg-type]
        duration_ms=duration_ms,
        model_calls=1,
        max_parallel_tool_calls=0,
        input_tokens=tokens[0],
        output_tokens=tokens[1],
        estimated_cost_usd=(tokens[0] * 0.10 + tokens[1] * 0.50) / 1e6,
        tool_calls=[
            ToolCallRecord(name=n, args={"purchase_id": p}, result_status="ok") for n, p in calls
        ],
        final_message=None,
    )
    return CaseRecord(
        case_id=case_id,
        category="valid",
        mode="sequential",
        architecture=architecture,
        repetition=repetition,
        attempt=attempt,
        started_at=datetime.now(UTC),
        model_id="m",
        prompt_version="p",
        prompt_hash="h",
        commit_sha="c",
        git_dirty=False,
        library_versions={},
        price_date="d",
        duration_ms=duration_ms,
        requests=[request],
        ledger=[
            {"id": i + 1, "purchase_id": p, "customer_id": c, "kind": "refund"}
            for i, (p, c) in enumerate(ledger)
        ],
        audit=list(audit),
        purchase_statuses={},
    )
