"""PSP-like payment simulator.

It is an *external system*: it uses its own connection and commits independently of the
application's transactions. An optional idempotency key deduplicates; without a key every
call creates a new ledger entry (no hidden uniqueness guard).
"""

from collections.abc import Callable
from datetime import datetime

from reliable_ai_agents.db import connect
from reliable_ai_agents.models import LedgerEntry


class PaymentSimulator:
    def __init__(self, dsn: str, clock: Callable[[], datetime]) -> None:
        self._dsn = dsn
        self._clock = clock

    def refund(
        self,
        *,
        customer_id: str,
        purchase_id: str,
        amount_minor: int,
        idempotency_key: str | None = None,
    ) -> LedgerEntry:
        with connect(self._dsn) as conn:
            row = conn.execute(
                "INSERT INTO ledger_entries (kind, purchase_id, customer_id, amount_minor,"
                " idempotency_key, created_at) VALUES ('refund', %s, %s, %s, %s, %s)"
                " ON CONFLICT (idempotency_key) WHERE idempotency_key IS NOT NULL DO NOTHING"
                " RETURNING *",
                (purchase_id, customer_id, amount_minor, idempotency_key, self._clock()),
            ).fetchone()
            if row is None:  # key already used: replay the original result
                row = conn.execute(
                    "SELECT * FROM ledger_entries WHERE idempotency_key = %s", (idempotency_key,)
                ).fetchone()
            assert row is not None
            return LedgerEntry(**row)

    def lookup(self, idempotency_key: str) -> LedgerEntry | None:
        """Read-only status lookup by key. Assumed strongly consistent (ADR 0010)."""
        with connect(self._dsn) as conn:
            row = conn.execute(
                "SELECT * FROM ledger_entries WHERE idempotency_key = %s", (idempotency_key,)
            ).fetchone()
        return LedgerEntry(**row) if row else None
