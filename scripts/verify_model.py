"""Phase 1 check: what does the pinned model actually support?

Makes a few tiny real API calls (a fraction of a cent). Reads ANTHROPIC_API_KEY
and MODEL_ID from the environment or a local .env file. Never prints the key.
"""

import os
import sys
from pathlib import Path

import anthropic

MODEL_ID_DEFAULT = "claude-haiku-5-5"

ECHO_TOOL = {
    "name": "get_purchase",
    "description": "Look up a purchase by its ID.",
    "input_schema": {
        "type": "object",
        "properties": {"purchase_id": {"type": "string"}},
        "required": ["purchase_id"],
    },
}


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


def main() -> int:
    load_dotenv(Path(".env"))
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY is not set (put it in .env).")
        return 1
    model = os.environ.get("MODEL_ID") or MODEL_ID_DEFAULT
    client = anthropic.Anthropic()
    base = {"model": model, "max_tokens": 200}

    # 1. Plain call: which model does the API report, and token usage.
    reply = client.messages.create(
        **base, messages=[{"role": "user", "content": "Reply with the word: ok"}]
    )
    print(f"requested model : {model}")
    print(f"reported model  : {reply.model}")
    print(f"usage           : in={reply.usage.input_tokens} out={reply.usage.output_tokens}")

    # 2. Can temperature be set to 0? SDK 2.x has no `temperature` parameter,
    # so send it raw via extra_body to see what the API itself says.
    try:
        client.messages.create(
            **base,
            extra_body={"temperature": 0},
            messages=[{"role": "user", "content": "Reply with the word: ok"}],
        )
        print("temperature=0   : ACCEPTED")
    except anthropic.BadRequestError as exc:
        print(f"temperature=0   : REJECTED ({exc.message})")

    # 3. Does it emit a tool call?
    reply = client.messages.create(
        **base,
        tools=[ECHO_TOOL],
        messages=[{"role": "user", "content": "What is purchase P-100?"}],
    )
    calls = [b for b in reply.content if b.type == "tool_use"]
    print(f"tool calling    : {'OK ' + str(calls[0].input) if calls else 'NO TOOL CALL'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
