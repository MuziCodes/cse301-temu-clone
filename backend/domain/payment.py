"""Polymorphic payment processors and immutable payment receipts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import secrets

from backend.domain.money import Money


@dataclass(frozen=True)
class PaymentReceipt:
    """Immutable receipt returned by every PaymentProcessor."""

    transaction_id: str
    method: str
    charged_cents: int
    fee_cents: int
    status: str
    reference: str


class PaymentProcessor(ABC):
    """Abstract strategy interface for processing checkout payments."""

    @abstractmethod
    def process(self, amount: Money, reference: str) -> PaymentReceipt:
        """Process ``amount`` for ``reference`` and return a PaymentReceipt."""


def _is_valid_luhn(card_digits: str) -> bool:
    """Validate a numeric card string using the Luhn checksum algorithm."""
    if not card_digits.isdigit() or not 13 <= len(card_digits) <= 19:
        return False
    total = 0
    for idx, ch in enumerate(card_digits[::-1]):
        digit = int(ch)
        if idx % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


class CardPaymentProcessor(PaymentProcessor):
    """Credit/debit card processor validating card numbers via Luhn check."""

    def __init__(self, card_number: str) -> None:
        """Initialize processor and validate the card number via Luhn."""
        digits = "".join(
            ch for ch in card_number if ch not in (" ", "-")
        )
        if not _is_valid_luhn(digits):
            raise ValueError("Invalid card number (failed Luhn check).")
        self._last4: str = digits[-4:]

    @property
    def last4(self) -> str:
        """Return the last 4 digits of the validated card."""
        return self._last4

    def process(self, amount: Money, reference: str) -> PaymentReceipt:
        """Authorize a card payment for positive ``amount``."""
        if amount.cents <= 0:
            raise ValueError("Payment amount must be strictly positive.")
        if not reference:
            raise ValueError("Payment reference must be non-empty.")
        txn_id = f"CARD-{secrets.token_hex(6).upper()}"
        return PaymentReceipt(
            transaction_id=txn_id,
            method="card",
            charged_cents=amount.cents,
            fee_cents=0,
            status="AUTHORIZED",
            reference=reference,
        )


class TemuWalletProcessor(PaymentProcessor):
    """Stored-value wallet processor enforcing sufficient balance."""

    def __init__(self, initial_balance: Money) -> None:
        """Initialize wallet processor with an encapsulated balance."""
        self.__balance: Money = initial_balance

    def get_balance(self) -> Money:
        """Observe the current remaining wallet balance."""
        return self.__balance

    def process(self, amount: Money, reference: str) -> PaymentReceipt:
        """Deduct ``amount`` from wallet balance if funds suffice."""
        if amount.cents <= 0:
            raise ValueError("Payment amount must be strictly positive.")
        if not reference:
            raise ValueError("Payment reference must be non-empty.")
        if amount > self.__balance:
            raise ValueError("Insufficient wallet balance.")
        self.__balance -= amount
        txn_id = f"WAL-{secrets.token_hex(6).upper()}"
        return PaymentReceipt(
            transaction_id=txn_id,
            method="wallet",
            charged_cents=amount.cents,
            fee_cents=0,
            status="PAID",
            reference=reference,
        )


class CashOnDeliveryProcessor(PaymentProcessor):
    """Cash-on-Delivery processor adding a fixed $1.99 handling fee."""

    COD_FEE_CENTS: int = 199

    def process(self, amount: Money, reference: str) -> PaymentReceipt:
        """Create a pending-collection receipt with COD handling fee."""
        if amount.cents <= 0:
            raise ValueError("Payment amount must be strictly positive.")
        if not reference:
            raise ValueError("Payment reference must be non-empty.")
        txn_id = f"COD-{secrets.token_hex(6).upper()}"
        return PaymentReceipt(
            transaction_id=txn_id,
            method="cod",
            charged_cents=amount.cents + self.COD_FEE_CENTS,
            fee_cents=self.COD_FEE_CENTS,
            status="PENDING_COLLECTION",
            reference=reference,
        )
