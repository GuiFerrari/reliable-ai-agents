"""Phase 3 spike: is langchain-anthropic / create_agent compatible with claude-haiku-5-5?

Checks the request payload offline (no sampling params), then makes ONE tiny real agent run
(a fraction of a cent). Reads ANTHROPIC_API_KEY from the environment or .env.
"""

import sys
from pathlib import Path

from langchain.agents import create_agent
from langchain_core.tools import tool

from reliable_ai_agents.llm import load_dotenv, make_model


@tool
def get_purchase(purchase_id: str) -> str:
    """Look up a purchase by its ID."""
    return f'{{"id": "{purchase_id}", "status": "completed"}}'


def main() -> int:
    load_dotenv(Path(".env"))
    model = make_model()
    payload = model._get_request_payload([("user", "hi")])
    banned = {"temperature", "top_p", "top_k"} & payload.keys()
    print(f"payload keys    : {sorted(payload)}")
    print(f"sampling params : {'FOUND ' + str(banned) if banned else 'none sent (OK)'}")

    agent = create_agent(model, tools=[get_purchase])
    result = agent.invoke({"messages": [("user", "What is the status of purchase P-100?")]})
    ai = [m for m in result["messages"] if m.type == "ai"]
    print(f"model calls     : {len(ai)}")
    print(f"tool calls      : {[c['name'] for m in ai for c in m.tool_calls]}")
    print(f"reported model  : {ai[-1].response_metadata.get('model_name')}")
    print(f"usage_metadata  : {[m.usage_metadata for m in ai]}")
    print(f"final           : {ai[-1].text[:120]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
