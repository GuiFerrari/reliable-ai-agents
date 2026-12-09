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

    def with_structured_output(self, schema, **kwargs):  # type: ignore[no-untyped-def]
        queue = iter(self.proposals)

        def call(_: object) -> dict:
            proposal = next(queue)
            return {
                "raw": ai("", tokens=self.tokens),
                "parsed": proposal,
                "parsing_error": None if proposal else ValueError("unparseable"),
            }

        return RunnableLambda(call)


def proposing(*proposals, tokens: tuple[int, int] = (100, 10)) -> ScriptedProposer:
    return ScriptedProposer(messages=iter([]), proposals=list(proposals), tokens=tokens)
