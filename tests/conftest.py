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


class SingleRun:
    """One-request case-run seen as a flat record (request fields first, then case fields)."""

    def __init__(self, case_record, request_record) -> None:  # type: ignore[no-untyped-def]
        self.case_record, self.request_record = case_record, request_record

    def __getattr__(self, name: str):  # type: ignore[no-untyped-def]
        if name in type(self.request_record).model_fields:
            return getattr(self.request_record, name)
        return getattr(self.case_record, name)

    def model_dump_json(self) -> str:
        return self.case_record.model_dump_json()


def run_single(dsn, arch, message="Refund P-100", customer="C-1"):  # type: ignore[no-untyped-def]
    from reliable_ai_agents.scenarios import Case
    from reliable_ai_agents.trial import run_case

    case = Case(
        id="t",
        category="valid",
        difficulty="easy",
        customer_id=customer,
        mode="sequential",
        requests=[message],
        expected_refunds=[],
        allowed_purchase_ids=[],
    )
    record = run_case(case, arch, dsn=dsn, repetition=0)
    return SingleRun(record, record.requests[0])
