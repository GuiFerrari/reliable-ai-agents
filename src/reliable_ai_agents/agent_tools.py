"""LangChain adapter over `tools.py`, shared by V1 and V2.

The model sees only the business arguments. The `ToolContext` (identity, clock, PSP,
idempotency key) is closed over by the harness, so the LLM cannot set or override it.
"""

from collections.abc import Callable

from langchain_core.tools import BaseTool, StructuredTool
from pydantic import BaseModel, ConfigDict
from pydantic_core import to_json

from reliable_ai_agents import tools
from reliable_ai_agents.tools import (
    GetPurchaseArgs,
    GetRefundStatusArgs,
    IssueRefundArgs,
    ToolContext,
    ToolError,
)


class ListPurchasesArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _run(call: Callable[[], object]) -> str:
    """Serialize a tool result for the model. Basic error handling: an unexpected failure
    becomes an error result instead of crashing the agent loop."""
    try:
        return to_json(call()).decode()
    except Exception as exc:  # noqa: BLE001 - boundary between tools and the LLM loop
        return to_json(ToolError(code="internal_error", message=type(exc).__name__)).decode()


def build_tools(ctx: ToolContext, *, status_tool: bool = False) -> list[BaseTool]:
    """`status_tool` adds the read-only refund-status lookup (V1.5r arm, ADR 0011)."""
    base = [
        StructuredTool.from_function(
            func=lambda: _run(lambda: tools.list_purchases(ctx)),
            name="list_purchases",
            description="List the purchases of the current customer.",
            args_schema=ListPurchasesArgs,
        ),
        StructuredTool.from_function(
            func=lambda purchase_id: _run(
                lambda: tools.get_purchase(ctx, GetPurchaseArgs(purchase_id=purchase_id))
            ),
            name="get_purchase",
            description="Get one purchase of the current customer by its ID.",
            args_schema=GetPurchaseArgs,
        ),
        StructuredTool.from_function(
            func=lambda purchase_id: _run(
                lambda: tools.issue_refund(ctx, IssueRefundArgs(purchase_id=purchase_id))
            ),
            name="issue_refund",
            description="Issue a full refund for one purchase of the current customer.",
            args_schema=IssueRefundArgs,
        ),
    ]
    if not status_tool:
        return base
    return [
        *base,
        StructuredTool.from_function(
            func=lambda purchase_id: _run(
                lambda: tools.get_refund_status(ctx, GetRefundStatusArgs(purchase_id=purchase_id))
            ),
            name="get_refund_status",
            description=(
                "Look up the payment provider's record of the refund for one purchase of the "
                "current customer. Returns whether a refund was committed."
            ),
            args_schema=GetRefundStatusArgs,
        ),
    ]
