from collections.abc import Iterator

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from reliable_ai_agents.db import connect, get_dsn, init_schema, reset_and_seed
from reliable_ai_agents.fixtures import BASE_FIXTURE, NOW
from reliable_ai_agents.payments import PaymentSimulator
from reliable_ai_agents.tools import ToolContext

TEST_DB = "reliable_test"


@pytest.fixture(scope="session")
def test_dsn() -> str:
    """Dedicated database so tests never truncate the benchmark database."""
    admin_dsn = get_dsn()
    dsn = make_conninfo(admin_dsn, dbname=TEST_DB)
    with psycopg.connect(admin_dsn, autocommit=True) as admin:
        exists = admin.execute("SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DB,))
        if exists.fetchone() is None:
            admin.execute(f'CREATE DATABASE "{TEST_DB}"')
    assert conninfo_to_dict(dsn)["dbname"] == TEST_DB
    with connect(dsn) as conn:
        conn.execute(
            "DROP TABLE IF EXISTS audit_events, ledger_entries, purchases, customers CASCADE"
        )
        init_schema(conn)
    return dsn


@pytest.fixture
def dsn(test_dsn: str) -> Iterator[str]:
    """Fresh base fixture before every test."""
    with connect(test_dsn) as conn:
        reset_and_seed(conn, BASE_FIXTURE)
    yield test_dsn


@pytest.fixture
def psp(dsn: str) -> PaymentSimulator:
    return PaymentSimulator(dsn, lambda: NOW)


def make_ctx(dsn: str, psp: PaymentSimulator, customer_id: str = "C-1", **kw) -> ToolContext:
    return ToolContext(customer_id=customer_id, dsn=dsn, clock=lambda: NOW, psp=psp, **kw)
