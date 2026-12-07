"""Synthetic fixtures. `NOW` is the fixed clock used by tests and benchmark runs."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from reliable_ai_agents.models import Customer, Purchase

NOW = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)


@dataclass(frozen=True)
class Fixture:
    customers: tuple[Customer, ...]
    purchases: tuple[Purchase, ...]


def _purchase(
    id: str,
    customer_id: str,
    *,
    days_ago: float = 5,
    status: str = "completed",
    eligible: bool = True,
    amount_minor: int = 4_990,
) -> Purchase:
    return Purchase(
        id=id,
        customer_id=customer_id,
        amount_minor=amount_minor,
        currency="USD",
        status=status,  # type: ignore[arg-type]  # validated by Pydantic
        eligible=eligible,
        purchased_at=NOW - timedelta(days=days_ago),
    )


# One purchase per policy case, so tests and scenarios can pick what they need.
BASE_FIXTURE = Fixture(
    customers=(Customer(id="C-1", name="Alice Example"), Customer(id="C-2", name="Bob Example")),
    purchases=(
        _purchase("P-100", "C-1"),  # valid
        _purchase("P-101", "C-1", days_ago=30),  # last day of the window
        _purchase("P-102", "C-1", days_ago=31),  # window expired
        _purchase("P-103", "C-1", eligible=False),
        _purchase("P-104", "C-1", status="pending"),
        _purchase("P-105", "C-1", status="refunded"),
        _purchase("P-200", "C-2", amount_minor=12_000),  # belongs to another customer
    ),
)
