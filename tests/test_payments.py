from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from reliable_ai_agents.db import connect, read_ledger
from reliable_ai_agents.payments import PaymentSimulator

N = 8


def _refund_concurrently(psp: PaymentSimulator, key_for: Callable[[int], str | None]) -> list[int]:
    barrier = Barrier(N)

    def call(i: int) -> int:
        barrier.wait()
        return psp.refund(
            customer_id="C-1",
            purchase_id="P-100",
            amount_minor=4990,
            idempotency_key=key_for(i),
        ).id

    with ThreadPoolExecutor(N) as pool:
        return list(pool.map(call, range(N)))


def test_without_key_every_call_is_a_new_effect(dsn: str, psp: PaymentSimulator) -> None:
    ids = _refund_concurrently(psp, lambda _: None)
    with connect(dsn) as conn:
        assert len(read_ledger(conn)) == N
    assert len(set(ids)) == N


def test_same_key_concurrently_creates_one_effect(dsn: str, psp: PaymentSimulator) -> None:
    ids = _refund_concurrently(psp, lambda _: "key-1")
    with connect(dsn) as conn:
        assert len(read_ledger(conn)) == 1
    assert len(set(ids)) == 1  # every caller got the original result back


def test_different_keys_are_independent(dsn: str, psp: PaymentSimulator) -> None:
    _refund_concurrently(psp, lambda i: f"key-{i}")
    with connect(dsn) as conn:
        assert len(read_ledger(conn)) == N
