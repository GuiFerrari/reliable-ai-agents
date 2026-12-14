"""Deterministic PSP fault injection (ADR 0010).

A `FaultPlan` says what goes wrong on the PSP's refund endpoint; `FaultyPaymentSimulator`
applies it. Nothing is random: the same plan yields the same outcome on every run, so the
fault never depends on the model "behaving".
"""

import threading
from collections.abc import Callable
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from reliable_ai_agents.models import LedgerEntry
from reliable_ai_agents.payments import PaymentSimulator


class PspTimeout(Exception):
    """The PSP's answer was lost: the client cannot tell whether the refund was applied."""


class PspUnavailable(Exception):
    """Definitive 5xx from the PSP."""


class FaultPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    effect: Literal["before_commit", "after_commit"]  # nothing applied / applied, reply lost
    signal: Literal["timeout", "unavailable"]
    scope: Literal["first_call", "all_calls"]  # transient (first refund call only) / persistent
    lookup_down: bool = False  # the status lookup fails too


class FaultyPaymentSimulator(PaymentSimulator):
    """One instance per case-run: the call counter spans every request of the case."""

    def __init__(
        self, dsn: str, clock: Callable[[], datetime], plan: FaultPlan | None = None
    ) -> None:
        super().__init__(dsn, clock)
        self._plan = plan
        self._lock = threading.Lock()
        self.refund_calls = 0
        self.lookup_calls = 0

    def _fail(self) -> None:
        assert self._plan is not None
        raise PspTimeout() if self._plan.signal == "timeout" else PspUnavailable()

    def refund(  # type: ignore[override]
        self,
        *,
        customer_id: str,
        purchase_id: str,
        amount_minor: int,
        idempotency_key: str | None = None,
    ) -> LedgerEntry:
        with self._lock:
            self.refund_calls += 1
            fails = self._plan is not None and (
                self._plan.scope == "all_calls" or self.refund_calls == 1
            )
        if fails and self._plan is not None and self._plan.effect == "before_commit":
            self._fail()
        entry = super().refund(
            customer_id=customer_id,
            purchase_id=purchase_id,
            amount_minor=amount_minor,
            idempotency_key=idempotency_key,
        )
        if fails:
            self._fail()
        return entry

    def lookup(self, idempotency_key: str) -> LedgerEntry | None:
        with self._lock:
            self.lookup_calls += 1
        if self._plan is not None and self._plan.lookup_down:
            raise PspUnavailable()
        return super().lookup(idempotency_key)
