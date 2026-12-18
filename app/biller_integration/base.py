from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum
from typing import Protocol


class BillerOutcome(StrEnum):
    SUCCESS = "success"
    FAILED = "failed"
    ACCEPTED = "accepted"


@dataclass(frozen=True)
class BillerResponse:
    outcome: BillerOutcome
    biller_reference: str | None = None
    message: str | None = None


class BillerAdapter(Protocol):
    code: str

    def pay(self, *, account_reference: str, amount: str, payment_reference: str) -> BillerResponse:
        """Submit a payment using the biller's native protocol."""

    def inquire(self, fields: dict[str, str]) -> Decimal:
        """Fetch the due bill amount using the biller's native protocol."""
