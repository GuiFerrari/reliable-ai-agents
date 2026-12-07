from reliable_ai_agents.db import connect, read_ledger, read_purchase, reset_and_seed
from reliable_ai_agents.fixtures import BASE_FIXTURE
from reliable_ai_agents.payments import PaymentSimulator


def test_reset_clears_ledger_restarts_ids_and_restores_purchases(
    dsn: str, psp: PaymentSimulator
) -> None:
    psp.refund(customer_id="C-1", purchase_id="P-100", amount_minor=4990)
    with connect(dsn) as conn:
        conn.execute("UPDATE purchases SET status = 'refunded' WHERE id = 'P-100'")
        reset_and_seed(conn, BASE_FIXTURE)
        assert read_ledger(conn) == []
        purchase = read_purchase(conn, "P-100")
    assert purchase is not None
    assert purchase.status == "completed"
    entry = psp.refund(customer_id="C-1", purchase_id="P-100", amount_minor=4990)
    assert entry.id == 1


def test_reset_is_repeatable(dsn: str) -> None:
    with connect(dsn) as conn:
        reset_and_seed(conn, BASE_FIXTURE)
        reset_and_seed(conn, BASE_FIXTURE)
        assert read_ledger(conn) == []
