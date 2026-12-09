"""V1 baseline agent: LLM + policy prompt + tool calling. No idempotency key, no validation."""

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langgraph.graph.state import CompiledStateGraph

from reliable_ai_agents.agent_tools import build_tools
from reliable_ai_agents.llm import make_model
from reliable_ai_agents.prompts import baseline_v1_prompt
from reliable_ai_agents.tools import ToolContext


def build_baseline_agent(
    ctx: ToolContext, model: BaseChatModel | None = None
) -> CompiledStateGraph:
    """`model` is injectable so tests can script responses without calling the LLM."""
    if ctx.idempotency_key_fn is not None:
        raise ValueError("V1 must not send an idempotency key (ADR 0001).")
    return create_agent(
        model or make_model(),
        tools=build_tools(ctx),
        system_prompt=baseline_v1_prompt(ctx.clock()),
    )
