"""V1 baseline agent: LLM + policy prompt + tool calling. No idempotency key, no validation.

The V1.5 ablation arm (ADR 0008) is this same agent with only the application-derived
idempotency key switched on: `allow_idempotency_key=True`.
"""

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langgraph.graph.state import CompiledStateGraph

from reliable_ai_agents.agent_tools import build_tools
from reliable_ai_agents.llm import make_model
from reliable_ai_agents.prompts import baseline_v1_prompt
from reliable_ai_agents.tools import ToolContext


def build_baseline_agent(
    ctx: ToolContext,
    model: BaseChatModel | None = None,
    *,
    allow_idempotency_key: bool = False,
) -> CompiledStateGraph:
    """`model` is injectable so tests can script responses without calling the LLM.

    Plain V1 refuses a context with a key (ADR 0001); only the V1.5 ablation opts in.
    """
    if ctx.idempotency_key_fn is not None and not allow_idempotency_key:
        raise ValueError("V1 must not send an idempotency key (ADR 0001).")
    return create_agent(
        model or make_model(),
        tools=build_tools(ctx),
        system_prompt=baseline_v1_prompt(ctx.clock()),
    )
