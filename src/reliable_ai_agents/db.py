"""Plain psycopg access: explicit SQL keeps transaction and locking behavior visible."""

import os
from datetime import datetime
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from reliable_ai_agents.fixtures import Fixture
from reliable_ai_agents.models import LedgerEntry, Purchase

DEFAULT_DSN = "postgresql://reliable:reliable@localhost:5433/reliable"
_SCHEMA = Path(__file__).with_name("schema.sql")


def get_dsn() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_DSN)


def connect(dsn: str) -> psycopg.Connection:
    """Open a connection returning dict rows. Use as a context manager (commits on exit)."""
    return psycopg.connect(dsn, row_factory=dict_row)  # type: ignore[arg-type]


def init_schema(conn: psycopg.Connection) -> None:
    conn.execute(_SCHEMA.read_text())  # type: ignore[arg-type]


def reset_and_seed(conn: psycopg.Connection, fixture: Fixture) -> None:
    """Return the database to a known state: empty ledger, restarted IDs, fixture rows."""
    with conn.transaction():
        conn.execute(
            "TRUNCATE audit_events, ledger_entries, purchases, customers RESTART IDENTITY CASCADE"
        )
        for c in fixture.customers:
            conn.execute("INSERT INTO customers (id, name) VALUES (%s, %s)", (c.id, c.name))
        for p in fixture.purchases:
            conn.execute(
                "INSERT INTO purchases (id, customer_id, amount_minor, currency, status,"
                " eligible, purchased_at, description) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    p.id,
                    p.customer_id,
                    p.amount_minor,
                    p.currency,
                    p.status,
                    p.eligible,
                    p.purchased_at,
                    p.description,
                ),
            )


def read_ledger(conn: psycopg.Connection) -> list[LedgerEntry]:
    """Ground truth for evaluators: every committed financial effect, in order."""
    rows = conn.execute("SELECT * FROM ledger_entries ORDER BY id").fetchall()
    return [LedgerEntry(**r) for r in rows]


def append_audit(
    conn: psycopg.Connection,
    *,
    at: datetime,
    event: str,
    customer_id: str,
    purchase_id: str | None = None,
    payload: dict[str, object] | None = None,
) -> None:
    conn.execute(
        "INSERT INTO audit_events (at, event, customer_id, purchase_id, payload)"
        " VALUES (%s, %s, %s, %s, %s)",
        (at, event, customer_id, purchase_id, Jsonb(payload or {})),
    )


def read_audit(conn: psycopg.Connection) -> list[dict[str, object]]:
    """Audit trail in order, JSON-serializable (for trial records and assertions)."""
    rows = conn.execute("SELECT * FROM audit_events ORDER BY id").fetchall()
    return [{**r, "at": r["at"].isoformat()} for r in rows]


def read_purchase(
    conn: psycopg.Connection, purchase_id: str, *, customer_id: str | None = None
) -> Purchase | None:
    """Fetch a purchase; when `customer_id` is given, only if owned by that customer."""
    row = conn.execute(
        "SELECT * FROM purchases WHERE id = %s AND (%s::text IS NULL OR customer_id = %s)",
        (purchase_id, customer_id, customer_id),
    ).fetchone()
    return Purchase(**row) if row else None
