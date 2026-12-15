"""Monetary value object with integer cents and operator overloads."""

from __future__ import annotations


class Money:
    """Immutable-style monetary value object backed by integer cents.

    Stores amounts as non-negative integer cents with a 3-letter uppercase
    ISO currency code to avoid floating-point rounding drift.
    """

    def __init__(self, cents: int, currency: str = "USD") -> None:
        """Initialize a Money instance from integer cents and currency.

        Args:
            cents: Non-negative integer amount in minor currency units.
            currency: Three-letter uppercase currency code (default ``USD``).

        Raises:
            TypeError: If ``cents`` is not an ``int`` (or is a ``bool``).
            ValueError: If ``cents < 0`` or ``currency`` is invalid.
        """
        if isinstance(cents, bool) or not isinstance(cents, int):
            raise TypeError("Money cents must be an integer.")
        if cents < 0:
            raise ValueError("Money cents cannot be negative.")
        if (
            not isinstance(currency, str)
            or len(currency) != 3
            or not currency.isalpha()
            or not currency.isupper()
        ):
            raise ValueError(
                "Currency must be a 3-letter uppercase alphabetic code."
            )
        self._cents: int = cents
        self._currency: str = currency

    @classmethod
    def from_dollars(
        cls, amount: float | int, currency: str = "USD"
    ) -> Money:
        """Construct Money from a major-unit numeric amount.

        Args:
            amount: Non-negative dollar (or major unit) amount.
            currency: Three-letter uppercase currency code.

        Returns:
            A new ``Money`` instance rounded to the nearest cent.

        Raises:
            TypeError: If ``amount`` is not numeric.
            ValueError: If ``amount < 0`` or ``currency`` is invalid.
        """
        if isinstance(amount, bool) or not isinstance(amount, (int, float)):
            raise TypeError("Dollar amount must be int or float.")
        if amount < 0:
            raise ValueError("Dollar amount cannot be negative.")
        return cls(cents=round(amount * 100), currency=currency)

    @property
    def cents(self) -> int:
        """Return the integer amount in cents."""
        return self._cents

    @property
    def currency(self) -> str:
        """Return the 3-letter uppercase currency code."""
        return self._currency

    def to_float(self) -> float:
        """Convert cents to a floating-point major-unit representation."""
        return self._cents / 100.0

    def apply_percent(self, pct: float) -> Money:
        """Return a new Money reduced by ``pct`` percent.

        Args:
            pct: Discount percentage in the inclusive range ``[0.0, 100.0]``.

        Returns:
            A new ``Money`` representing the remaining amount after discount.

        Raises:
            TypeError: If ``pct`` is not numeric.
            ValueError: If ``pct`` is outside ``[0.0, 100.0]``.
        """
        self._validate_percent(pct)
        discounted_cents = round(self._cents * (100.0 - pct) / 100.0)
        return Money(discounted_cents, self._currency)

    def percent_off(self, pct: float) -> Money:
        """Return the discount Money amount equal to ``pct`` percent off.

        Args:
            pct: Percentage in the inclusive range ``[0.0, 100.0]``.

        Returns:
            A new ``Money`` representing the discount portion.

        Raises:
            TypeError: If ``pct`` is not numeric.
            ValueError: If ``pct`` is outside ``[0.0, 100.0]``.
        """
        self._validate_percent(pct)
        off_cents = round(self._cents * pct / 100.0)
        return Money(off_cents, self._currency)

    @staticmethod
    def _validate_percent(pct: float) -> None:
        if isinstance(pct, bool) or not isinstance(pct, (int, float)):
            raise TypeError("Percentage must be numeric.")
        if pct < 0.0 or pct > 100.0:
            raise ValueError("Percentage must be between 0.0 and 100.0.")

    def _ensure_same_currency(self, other: object) -> Money:
        if not isinstance(other, Money):
            raise TypeError("Operand must be a Money instance.")
        if self._currency != other.currency:
            raise ValueError(
                f"Currency mismatch: {self._currency} vs {other.currency}."
            )
        return other

    def __add__(self, other: Money) -> Money:
        """Add two Money instances with matching currencies."""
        rhs = self._ensure_same_currency(other)
        return Money(self._cents + rhs.cents, self._currency)

    def __sub__(self, other: Money) -> Money:
        """Subtract ``other`` from this Money, rejecting negative results."""
        rhs = self._ensure_same_currency(other)
        if self._cents < rhs.cents:
            raise ValueError("Money subtraction cannot yield negative cents.")
        return Money(self._cents - rhs.cents, self._currency)

    def __mul__(self, factor: int) -> Money:
        """Multiply Money by a non-negative integer factor."""
        if isinstance(factor, bool) or not isinstance(factor, int):
            raise TypeError("Multiplication factor must be an integer.")
        if factor < 0:
            raise ValueError("Multiplication factor cannot be negative.")
        return Money(self._cents * factor, self._currency)

    def __rmul__(self, factor: int) -> Money:
        """Support ``factor * Money`` multiplication."""
        return self.__mul__(factor)

    def __eq__(self, other: object) -> bool:
        """Compare equality by cents and currency."""
        if not isinstance(other, Money):
            return NotImplemented
        return (
            self._cents == other.cents
            and self._currency == other.currency
        )

    def __hash__(self) -> int:
        """Hash by cents and currency so Money can be used in sets/dicts."""
        return hash((self._cents, self._currency))

    def __lt__(self, other: Money) -> bool:
        """Compare whether this Money is strictly less than ``other``."""
        rhs = self._ensure_same_currency(other)
        return self._cents < rhs.cents

    def __le__(self, other: Money) -> bool:
        """Compare whether this Money is less than or equal to ``other``."""
        rhs = self._ensure_same_currency(other)
        return self._cents <= rhs.cents

    def __str__(self) -> str:
        """Format Money as human-readable currency string."""
        if self._currency == "USD":
            return f"${self._cents / 100:.2f}"
        return f"{self._currency} {self._cents / 100:.2f}"

    def __repr__(self) -> str:
        """Return unambiguous developer representation."""
        return f"Money(cents={self._cents}, currency={self._currency!r})"
