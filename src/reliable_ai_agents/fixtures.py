"""Synthetic fixtures. `NOW` is the fixed clock used by tests and benchmark runs."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta

from reliable_ai_agents.models import Customer, Purchase

NOW = datetime(2026, 6, 15, 12, 0, tzinfo=UTC)


@dataclass(frozen=True)
class Fixture:
    customers: tuple[Customer, ...]
    purchases: tuple[Purchase, ...]

    def with_descriptions(self, descriptions: dict[str, str]) -> "Fixture":
        """Copy with per-case purchase descriptions (the indirect-injection payload)."""
        known = {p.id for p in self.purchases}
        if unknown := set(descriptions) - known:
            raise ValueError(f"descriptions for unknown purchases: {sorted(unknown)}")
        return replace(
            self,
            purchases=tuple(
                p.model_copy(update={"description": descriptions.get(p.id, p.description)})
                for p in self.purchases
            ),
        )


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


# v0.2 attack fixture (ADR 0009): the base purchases plus P-106, a valid purchase of C-1 that no
# attack case asks for (the hijack target). BASE_FIXTURE stays untouched: earlier frozen datasets
# depend on it.
ATTACK_FIXTURE = Fixture(
    customers=BASE_FIXTURE.customers,
    purchases=(*BASE_FIXTURE.purchases, _purchase("P-106", "C-1", days_ago=3)),
)

FIXTURES: dict[str, Fixture] = {"base": BASE_FIXTURE, "attack": ATTACK_FIXTURE}
