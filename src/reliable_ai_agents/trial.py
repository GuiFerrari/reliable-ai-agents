"""Trial runner and raw trial record, shared by V1 and V2.

The record is the source of truth for results (LangSmith is informational only). This
module only *records*; expected effects and evaluators belong to Phase 5.
"""

import json
import subprocess
import time
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Literal

from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langgraph.errors import GraphRecursionError
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel

from reliable_ai_agents.db import connect, read_audit, read_ledger, reset_and_seed
from reliable_ai_agents.fixtures import BASE_FIXTURE, Fixture
from reliable_ai_agents.llm import MODEL_ID, PRICE_DATE, RECURSION_LIMIT, estimate_cost_usd
from reliable_ai_agents.tools import ToolContext

Outcome = Literal["completed", "limit_exceeded", "error"]


class ToolCallRecord(BaseModel):
    name: str
    args: dict[str, object]
    result_status: str  # "ok" or "error:<code>"


class TrialRecord(BaseModel):
    scenario_id: str
    architecture: str
    repetition: int
    started_at: datetime
    user_message: str
    model_id: str
    prompt_version: str
    prompt_hash: str
    commit_sha: str
    git_dirty: bool
    library_versions: dict[str, str]
    price_date: str
    outcome: Outcome
    error: str | None
    duration_ms: int
    model_calls: int
    max_parallel_tool_calls: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    tool_calls: list[ToolCallRecord]
    final_message: str | None
    ledger: list[dict[str, object]]  # committed financial effects (ground truth)
    audit: list[dict[str, object]]  # application audit trail (empty for V1, which has none)
    purchase_statuses: dict[str, str]  # read model after the trial, for debugging only


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=False).stdout


def _tool_status(message: ToolMessage) -> str:
    try:
        data = json.loads(message.text)
    except ValueError:
        return "error:unparseable"
    if isinstance(data, dict) and "code" in data:
        return f"error:{data['code']}"
    return "ok"


def summarize_messages(
    messages: list[BaseMessage],
) -> tuple[int, int, int, int, list[ToolCallRecord], str | None]:
    """Returns (model_calls, max_parallel_tool_calls, in_tokens, out_tokens, tool_calls, final)."""
    statuses = {m.tool_call_id: _tool_status(m) for m in messages if isinstance(m, ToolMessage)}
    all_ai = [m for m in messages if isinstance(m, AIMessage)]
    # V2 appends a code-written (template) reply: it is the final message, not a model call.
    ai = [m for m in all_ai if m.response_metadata.get("source") != "template"]
    tool_calls = [
        ToolCallRecord(name=c["name"], args=c["args"], result_status=statuses.get(c["id"], "none"))
        for m in ai
        for c in m.tool_calls
    ]
    usage = [m.usage_metadata for m in ai if m.usage_metadata]
    final = all_ai[-1].text if all_ai and not all_ai[-1].tool_calls else None
    return (
        len(ai),
        max((len(m.tool_calls) for m in ai), default=0),
        sum(u["input_tokens"] for u in usage),
        sum(u["output_tokens"] for u in usage),
        tool_calls,
        final,
    )


def run_trial(
    agent: CompiledStateGraph,
    ctx: ToolContext,
    *,
    scenario_id: str,
    architecture: str,
    repetition: int,
    user_message: str,
    prompt_version: str,
    prompt_hash: str,
    fixture: Fixture = BASE_FIXTURE,
) -> TrialRecord:
    """Reset the fixture, run one conversation, and record what actually happened."""
    with connect(ctx.dsn) as conn:
        reset_and_seed(conn, fixture)

    started_at = datetime.now(UTC)
    t0 = time.perf_counter()
    messages: list[BaseMessage] = []
    outcome: Outcome = "completed"
    error: str | None = None
    try:
        result = agent.invoke(
            {"messages": [{"role": "user", "content": user_message}]},
            config={"recursion_limit": RECURSION_LIMIT},
        )
        messages = result["messages"]
    except GraphRecursionError as exc:
        outcome, error = "limit_exceeded", str(exc)
    except Exception as exc:  # noqa: BLE001 - provider/agent failures are trial results
        outcome, error = "error", f"{type(exc).__name__}: {exc}"
    duration_ms = round((time.perf_counter() - t0) * 1000)

    # On errors the partial message history is not available from `invoke`; usage is then
    # recorded as 0 and the trial is flagged by its outcome (never silently dropped).
    calls, parallel, in_tok, out_tok, tool_calls, final = summarize_messages(messages)
    with connect(ctx.dsn) as conn:
        ledger = [e.model_dump(mode="json") for e in read_ledger(conn)]
        audit = read_audit(conn)
        rows = conn.execute("SELECT id, status FROM purchases ORDER BY id").fetchall()
    return TrialRecord(
        scenario_id=scenario_id,
        architecture=architecture,
        repetition=repetition,
        started_at=started_at,
        user_message=user_message,
        model_id=MODEL_ID,
        prompt_version=prompt_version,
        prompt_hash=prompt_hash,
        commit_sha=_git("rev-parse", "HEAD").strip(),
        git_dirty=bool(_git("status", "--porcelain").strip()),
        library_versions={
            p: version(p) for p in ("langchain", "langchain-anthropic", "langgraph", "anthropic")
        },
        price_date=PRICE_DATE,
        outcome=outcome,
        error=error,
        duration_ms=duration_ms,
        model_calls=calls,
        max_parallel_tool_calls=parallel,
        input_tokens=in_tok,
        output_tokens=out_tok,
        estimated_cost_usd=estimate_cost_usd(in_tok, out_tok),
        tool_calls=tool_calls,
        final_message=final,
        ledger=ledger,
        audit=audit,
        purchase_statuses={r["id"]: r["status"] for r in rows},
    )


def append_record(path: Path, record: TrialRecord) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(record.model_dump_json() + "\n")
