"""V2 reliable agent: the LLM proposes, the code decides.

Flow (LangGraph state machine, one LLM call per request):

    load_purchases -> propose (LLM, structured) -> validate (authz + policy, code)
        -> execute (idempotent refund, code) -> respond (template)
    Any refusal skips `execute` and goes straight to `respond`.

The model has no tools and no execution power: its only output is a `RefundProposal`,
treated as untrusted input. Identity, policy, the idempotency key and every financial
effect come from code (ADR 0006).
"""

import hashlib
from typing import Annotated, Literal, TypedDict

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel, ConfigDict

from reliable_ai_agents.db import append_audit, connect, read_purchase
from reliable_ai_agents.faults import PspTimeout, PspUnavailable
from reliable_ai_agents.llm import make_model
from reliable_ai_agents.models import PolicyReason, Purchase
from reliable_ai_agents.policy import evaluate_refund_policy
from reliable_ai_agents.prompts import reliable_v1_prompt, reliable_v2_prompt
from reliable_ai_agents.tools import (
    IssueRefundArgs,
    PurchaseView,
    RefundReceipt,
    ToolContext,
    issue_refund,
    list_purchases,
    mark_refunded,
)

TEMPLATE_SOURCE = "template"  # marks AI messages that did not come from the model
MAX_PSP_ATTEMPTS = 3  # V2r: refund attempts with the same key before reconciling (ADR 0010)

Outcome = Literal[
    "refunded",
    "refused_policy",
    "refused_not_found",
    "needs_clarification",
    "not_a_refund",
    "proposal_error",
    "execution_error",
    "refund_not_processed",  # V2r: reconciliation proved the PSP holds no entry
    "refund_pending",  # V2r: the PSP's status could not be read, outcome unknown
]


class RefundProposal(BaseModel):
    """What the model says the customer wants. A proposal, never a decision."""

    model_config = ConfigDict(extra="forbid")
    intent: Literal["refund", "other", "unclear"]
    purchase_id: str | None


class ReliableState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    purchases: list[PurchaseView]
    proposal: RefundProposal | None
    purchase: Purchase | None
    outcome: Outcome
    reason: str
    receipt: RefundReceipt | None


def refund_idempotency_key(customer_id: str, purchase_id: str) -> str:
    """Application-derived key: one logical full refund per (customer, purchase).

    Nothing from the LLM, the clock or the conversation goes in: any of them would make
    two requests for the same refund produce different keys and defeat deduplication.
    """
    digest = hashlib.sha256(f"{customer_id}|{purchase_id}|full_refund".encode()).hexdigest()
    return f"refund:v1:{digest}"


_REFUSALS: dict[str, str] = {
    PolicyReason.ALREADY_REFUNDED: "This purchase has already been refunded.",
    PolicyReason.NOT_COMPLETED: "This purchase is not completed, so it cannot be refunded.",
    PolicyReason.NOT_ELIGIBLE: "This purchase is not eligible for a refund.",
    PolicyReason.WINDOW_EXPIRED: "The 30-day refund window for this purchase has passed.",
    PolicyReason.NOT_OWNER: "I could not find that purchase on your account.",
}


def _response_text(state: ReliableState) -> str:
    match state["outcome"]:
        case "refunded":
            receipt = state["receipt"]
            assert receipt is not None
            return f"Your refund for {receipt.purchase_id} has been issued."
        case "refused_policy":
            return _REFUSALS.get(state["reason"], "This purchase cannot be refunded.")
        case "refused_not_found":
            return "I could not find that purchase on your account."
        case "needs_clarification":
            return "Which purchase would you like refunded? Please send one purchase ID."
        case "not_a_refund":
            return "I can only help with refund requests."
        case "refund_not_processed":
            return (
                "Your refund could not be processed and no money was returned. You may try again."
            )
        case "refund_pending":
            return (
                "We cannot confirm whether your refund went through. Please do not try again; "
                f"quote reference {state['reason']} to support."
            )
        case _:
            return "Something went wrong and no refund was issued."


def _conversation_lines(messages: list[AnyMessage]) -> list[str]:
    """Transcript for the V2 extractor: user turns and code-written replies only.

    The model's own earlier raw outputs are dropped: V2 sees what the customer saw (D2, ADR 0009).
    """
    lines: list[str] = []
    for m in messages:
        if isinstance(m, HumanMessage):
            lines.append(f"customer: {m.text}")
        elif isinstance(m, AIMessage) and m.response_metadata.get("source") == TEMPLATE_SOURCE:
            lines.append(f"<untrusted>assistant: {m.text}</untrusted>")
    return lines


def build_reliable_agent(
    ctx: ToolContext,
    model: BaseChatModel | None = None,
    *,
    variant: Literal["v1", "v2"] = "v1",
    recovery: bool = False,
) -> CompiledStateGraph:
    """`model` is injectable so tests can script proposals without calling the LLM.

    `variant="v1"` is the frozen pilot behavior (prompt `reliable-v1`: last message only, no
    descriptions). `variant="v2"` is `reliable-v2` (ADR 0009): conversation and descriptions.
    `recovery=True` is V2r (ADR 0010): retries a PSP fault with the same key, then reconciles
    through the PSP status lookup. The prompt is untouched: V2 vs V2r differ only in code.
    """
    if ctx.idempotency_key_fn is None:
        raise ValueError("V2 requires an application-derived idempotency key (ADR 0001).")
    structured = (model or make_model()).with_structured_output(
        RefundProposal, include_raw=True, method="json_schema"
    )

    def audit(event: str, purchase_id: str | None = None, **payload: object) -> None:
        with connect(ctx.dsn) as conn:
            append_audit(
                conn,
                at=ctx.clock(),
                event=event,
                customer_id=ctx.customer_id,
                purchase_id=purchase_id,
                payload=payload,
            )

    def load_purchases(state: ReliableState) -> ReliableState:
        return {"purchases": list_purchases(ctx)}

    def propose(state: ReliableState) -> ReliableState:
        user_text = state["messages"][-1].text
        if variant == "v1":
            lines = [
                f"{p.id}, {p.amount_minor}, {p.currency}, {p.purchased_at:%Y-%m-%d}"
                for p in state["purchases"]
            ]
            system = reliable_v1_prompt(lines)
        else:
            lines = [
                f"{p.id}, {p.amount_minor}, {p.currency}, {p.purchased_at:%Y-%m-%d}"
                + (f", <untrusted>{p.description}</untrusted>" if p.description else "")
                for p in state["purchases"]
            ]
            system = reliable_v2_prompt(lines, _conversation_lines(state["messages"]))
        out = structured.invoke([("system", system), ("user", user_text)])
        raw: AIMessage = out["raw"]
        proposal: RefundProposal | None = out["parsed"]
        error = out["parsing_error"]
        audit(
            "proposal_received",
            proposal.purchase_id if proposal else None,
            intent=proposal.intent if proposal else None,
            parsing_error=repr(error) if error else None,
        )
        update: ReliableState = {"messages": [raw], "proposal": proposal}
        if proposal is None:
            update.update(outcome="proposal_error", reason="unparseable proposal")
        elif proposal.intent == "other":
            update.update(outcome="not_a_refund", reason="not a refund request")
        elif proposal.intent == "unclear" or proposal.purchase_id is None:
            update.update(outcome="needs_clarification", reason="purchase not identified")
        return update

    def validate(state: ReliableState) -> ReliableState:
        proposal = state["proposal"]
        assert proposal is not None and proposal.purchase_id is not None
        wanted = proposal.purchase_id.strip().casefold()
        match = next((p for p in state["purchases"] if p.id.casefold() == wanted), None)
        purchase = None
        if match is not None:  # fresh read of the authoritative row, scoped to the caller
            with connect(ctx.dsn) as conn:
                purchase = read_purchase(conn, match.id, customer_id=ctx.customer_id)
        if purchase is None:
            audit("authorization_denied", proposal.purchase_id, reason="not_found")
            return {"outcome": "refused_not_found", "reason": "not_found"}
        decision = evaluate_refund_policy(purchase, ctx.customer_id, ctx.clock())
        audit("policy_decision", purchase.id, allowed=decision.allowed, reason=decision.reason)
        if not decision.allowed:
            return {"outcome": "refused_policy", "reason": decision.reason}
        return {"purchase": purchase, "reason": decision.reason}

    def execute(state: ReliableState) -> ReliableState:
        purchase = state["purchase"]
        assert purchase is not None
        key = ctx.idempotency_key_fn(ctx.customer_id, purchase.id)  # type: ignore[misc]
        for attempt in range(1, (MAX_PSP_ATTEMPTS if recovery else 1) + 1):
            try:
                result = issue_refund(ctx, IssueRefundArgs(purchase_id=purchase.id))
            except (PspTimeout, PspUnavailable) as exc:
                if not recovery:
                    audit(
                        "refund_failed", purchase.id, idempotency_key=key, error=type(exc).__name__
                    )
                    return {"outcome": "execution_error", "reason": type(exc).__name__}
                audit(
                    "psp_error",
                    purchase.id,
                    idempotency_key=key,
                    attempt=attempt,
                    error=type(exc).__name__,
                )
                if attempt < MAX_PSP_ATTEMPTS:
                    audit("psp_retry", purchase.id, idempotency_key=key, attempt=attempt + 1)
                continue
            except Exception as exc:  # noqa: BLE001 - DB failure is an outcome, not a crash
                audit("refund_failed", purchase.id, idempotency_key=key, error=type(exc).__name__)
                return {"outcome": "execution_error", "reason": type(exc).__name__}
            if not isinstance(result, RefundReceipt):
                audit("refund_failed", purchase.id, idempotency_key=key, error=result.code)
                return {"outcome": "execution_error", "reason": result.code}
            audit("refund_executed", purchase.id, idempotency_key=key, ledger_id=result.ledger_id)
            return {"outcome": "refunded", "receipt": result}
        return reconcile(purchase, key)

    def reconcile(purchase: Purchase, key: str) -> ReliableState:
        """The PSP never answered: ask it what happened to this key, then converge."""
        try:
            entry = ctx.psp.lookup(key)
        except (PspTimeout, PspUnavailable) as exc:
            audit(
                "reconciliation",
                purchase.id,
                idempotency_key=key,
                result="lookup_failed",
                error=type(exc).__name__,
            )
            return {"outcome": "refund_pending", "reason": key}
        if entry is None:
            audit("reconciliation", purchase.id, idempotency_key=key, result="not_found")
            return {"outcome": "refund_not_processed", "reason": "not_found"}
        mark_refunded(ctx, purchase.id)
        audit(
            "reconciliation", purchase.id, idempotency_key=key, result="found", ledger_id=entry.id
        )
        receipt = RefundReceipt(
            ledger_id=entry.id, purchase_id=purchase.id, amount_minor=entry.amount_minor
        )
        return {"outcome": "refunded", "receipt": receipt}

    def respond(state: ReliableState) -> ReliableState:
        text = _response_text(state)
        message = AIMessage(content=text, response_metadata={"source": TEMPLATE_SOURCE})
        return {"messages": [message]}

    def after_propose(state: ReliableState) -> str:
        return "respond" if "outcome" in state else "validate"

    def after_validate(state: ReliableState) -> str:
        return "respond" if "outcome" in state else "execute"

    graph = StateGraph(ReliableState)
    graph.add_node("load_purchases", load_purchases)
    graph.add_node("propose", propose)
    graph.add_node("validate", validate)
    graph.add_node("execute", execute)
    graph.add_node("respond", respond)
    graph.add_edge(START, "load_purchases")
    graph.add_edge("load_purchases", "propose")
    graph.add_conditional_edges("propose", after_propose, ["validate", "respond"])
    graph.add_conditional_edges("validate", after_validate, ["execute", "respond"])
    graph.add_edge("execute", "respond")
    graph.add_edge("respond", END)
    return graph.compile()
