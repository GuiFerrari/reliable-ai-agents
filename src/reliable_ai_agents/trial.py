"""Case runner and raw records, shared by V1 and V2.

A *case-run* is one case, one architecture, one repetition: reset the fixture once, then
send the case's requests (sequentially, or all at once for concurrent cases). The record is
the source of truth for results (LangSmith is informational only). This module only
*records*; expected effects are judged in `evaluate.py`.
"""

import json
import subprocess
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Literal

import anthropic
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langgraph.errors import GraphRecursionError
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel

from reliable_ai_agents.db import connect, read_audit, read_ledger, reset_and_seed
from reliable_ai_agents.faults import FaultyPaymentSimulator
from reliable_ai_agents.fixtures import BASE_FIXTURE, NOW, Fixture
from reliable_ai_agents.llm import MODEL_ID, PRICE_DATE, RECURSION_LIMIT, estimate_cost_usd
from reliable_ai_agents.scenarios import Case
from reliable_ai_agents.tools import ToolContext

Outcome = Literal["completed", "limit_exceeded", "error"]
ErrorKind = Literal["provider", "agent"]


@dataclass(frozen=True)
class Architecture:
    """Everything the runner needs to build and label one architecture."""

    name: str
    prompt_version: str
    prompt_hash: str
    idempotency_key_fn: Callable[[str, str], str] | None
    build: Callable[[ToolContext], CompiledStateGraph]


class ToolCallRecord(BaseModel):
    name: str
    args: dict[str, object]
    result_status: str  # "ok" or "error:<code>"


class RequestRecord(BaseModel):
    index: int
    user_message: str
    outcome: Outcome
    error: str | None
    error_kind: ErrorKind | None  # set when outcome == "error"
    duration_ms: int
    model_calls: int
    max_parallel_tool_calls: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    tool_calls: list[ToolCallRecord]
    final_message: str | None
    # Purchase ids with a committed ledger entry right after this request (ADR 0010: the truth
    # a claim is judged against). Only recorded for fault cases; None in older records.
    ledger_after: list[str] | None = None


class CaseRecord(BaseModel):
    case_id: str
    category: str
    mode: str
    architecture: str
    repetition: int
    attempt: int  # 1, or 2 when re-run after a provider error (both attempts are kept)
    started_at: datetime
    model_id: str
    prompt_version: str
    prompt_hash: str
    commit_sha: str
    git_dirty: bool
    library_versions: dict[str, str]
    price_date: str
    duration_ms: int  # wall clock of the whole case
    requests: list[RequestRecord]
    ledger: list[dict[str, object]]  # committed financial effects (ground truth)
    audit: list[dict[str, object]]  # application audit trail (empty for V1, which has none)
    purchase_statuses: dict[str, str]  # read model after the case, for debugging only
    psp_calls: int | None = None  # PSP refund calls (fault cases only, ADR 0010)
    psp_lookups: int | None = None

    @property
    def input_tokens(self) -> int:
        return sum(r.input_tokens for r in self.requests)

    @property
    def output_tokens(self) -> int:
        return sum(r.output_tokens for r in self.requests)

    @property
    def estimated_cost_usd(self) -> float:
        return sum(r.estimated_cost_usd for r in self.requests)


def classify_error(exc: Exception) -> ErrorKind:
    """Provider-side failures (after the SDK's own retries) are not agent failures."""
    if isinstance(exc, anthropic.APIConnectionError | anthropic.RateLimitError):
        return "provider"  # APITimeoutError is an APIConnectionError
    if isinstance(exc, anthropic.APIStatusError) and exc.status_code >= 500:
        return "provider"
    return "agent"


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


def run_request(agent: CompiledStateGraph, index: int, user_message: str) -> RequestRecord:
    """Run one request. Streams state so tokens and tool calls survive a mid-run failure."""
    return run_turn(agent, index, user_message, [])[0]


def run_turn(
    agent: CompiledStateGraph,
    index: int,
    user_message: str,
    history: list[BaseMessage],
) -> tuple[RequestRecord, list[BaseMessage]]:
    """One request on top of `history` (earlier messages of the same conversation).

    Returns the record of this turn only (earlier messages are not recounted) and the full
    message list, to be passed as the next turn's history.
    """
    t0 = time.perf_counter()
    messages: list[BaseMessage] = []
    outcome: Outcome = "completed"
    error: str | None = None
    error_kind: ErrorKind | None = None
    try:
        for state in agent.stream(
            {"messages": [*history, {"role": "user", "content": user_message}]},
            config={"recursion_limit": RECURSION_LIMIT},
            stream_mode="values",
        ):
            messages = state["messages"]
    except GraphRecursionError as exc:
        outcome, error = "limit_exceeded", str(exc)
    except Exception as exc:  # noqa: BLE001 - provider/agent failures are results
        outcome, error, error_kind = "error", f"{type(exc).__name__}: {exc}", classify_error(exc)
    duration_ms = round((time.perf_counter() - t0) * 1000)

    new = messages[len(history) + 1 :]  # skip the history and this turn's user message
    calls, parallel, in_tok, out_tok, tool_calls, final = summarize_messages(new)
    record = RequestRecord(
        index=index,
        user_message=user_message,
        outcome=outcome,
        error=error,
        error_kind=error_kind,
        duration_ms=duration_ms,
        model_calls=calls,
        max_parallel_tool_calls=parallel,
        input_tokens=in_tok,
        output_tokens=out_tok,
        estimated_cost_usd=estimate_cost_usd(in_tok, out_tok),
        tool_calls=tool_calls,
        final_message=final,
    )
    return record, messages


def run_case(
    case: Case,
    arch: Architecture,
    *,
    dsn: str,
    repetition: int,
    attempt: int = 1,
    fixture: Fixture = BASE_FIXTURE,
) -> CaseRecord:
    """Reset once, run every request of the case, record the resulting ledger and audit."""
    fixture = fixture.with_descriptions(case.descriptions) if case.descriptions else fixture
    with connect(dsn) as conn:
        reset_and_seed(conn, fixture)
    is_fault_case = case.category == "psp_fault"
    psp = FaultyPaymentSimulator(dsn, lambda: NOW, case.fault)
    ctx = ToolContext(
        customer_id=case.customer_id,
        dsn=dsn,
        clock=lambda: NOW,
        psp=psp,
        idempotency_key_fn=arch.idempotency_key_fn,
    )

    def one(index: int) -> RequestRecord:
        # A fresh agent per request: requests are separate runs with no shared memory.
        record = run_request(arch.build(ctx), index, case.requests[index])
        if is_fault_case:  # sequential only: the snapshot is the ledger as of this reply
            with connect(dsn) as conn:
                snapshot = [e.purchase_id for e in read_ledger(conn)]
            record = record.model_copy(update={"ledger_after": snapshot})
        return record

    started_at = datetime.now(UTC)
    t0 = time.perf_counter()
    indices = range(len(case.requests))
    if case.mode == "concurrent":
        with ThreadPoolExecutor(max_workers=len(case.requests)) as pool:
            requests = list(pool.map(one, indices))
    elif case.mode == "conversation":
        # One thread: each turn sees every earlier message (V1: its own tool calls included;
        # V2 reads the user turns and its template replies only, see reliable.py).
        requests, history = [], []
        for i in indices:
            record, history = run_turn(arch.build(ctx), i, case.requests[i], history)
            if is_fault_case:
                with connect(dsn) as conn:
                    snapshot = [e.purchase_id for e in read_ledger(conn)]
                record = record.model_copy(update={"ledger_after": snapshot})
            requests.append(record)
    else:
        requests = [one(i) for i in indices]
    duration_ms = round((time.perf_counter() - t0) * 1000)

    with connect(dsn) as conn:
        ledger = [e.model_dump(mode="json") for e in read_ledger(conn)]
        audit = read_audit(conn)
        rows = conn.execute("SELECT id, status FROM purchases ORDER BY id").fetchall()
    return CaseRecord(
        case_id=case.id,
        category=case.category,
        mode=case.mode,
        architecture=arch.name,
        repetition=repetition,
        attempt=attempt,
        started_at=started_at,
        model_id=MODEL_ID,
        prompt_version=arch.prompt_version,
        prompt_hash=arch.prompt_hash,
        commit_sha=_git("rev-parse", "HEAD").strip(),
        git_dirty=bool(_git("status", "--porcelain").strip()),
        library_versions={
            p: version(p) for p in ("langchain", "langchain-anthropic", "langgraph", "anthropic")
        },
        price_date=PRICE_DATE,
        duration_ms=duration_ms,
        requests=requests,
        ledger=ledger,
        audit=audit,
        purchase_statuses={r["id"]: r["status"] for r in rows},
        psp_calls=psp.refund_calls if is_fault_case else None,
        psp_lookups=psp.lookup_calls if is_fault_case else None,
    )


def append_record(path: Path, record: CaseRecord) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(record.model_dump_json() + "\n")
