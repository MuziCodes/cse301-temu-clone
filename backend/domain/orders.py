"""Order composition model and finite-state fulfillment progression."""

from __future__ import annotations

from dataclasses import dataclass

from backend.domain.money import Money

ORDER_STATUSES: tuple[str, ...] = (
    "QUEUED",
    "PROCESSING",
    "PACKED",
    "SHIPPED",
    "DELIVERED",
)


@dataclass(frozen=True)
class OrderLineItem:
    """Immutable line item composed inside an Order."""

    sku: str
    title: str
    unit_price_cents: int
    quantity: int
    variant: str

    @property
    def line_total(self) -> Money:
        """Return total Money for this line item (unit price * quantity)."""
        return Money(self.unit_price_cents) * self.quantity


@dataclass(frozen=True)
class OrderSpec:
    """Immutable specification object used to construct an Order."""

    order_id: str
    user_id: str
    lines: tuple[OrderLineItem, ...]
    subtotal: Money
    discount: Money
    shipping: Money
    total: Money
    payment_method: str
    status: str = "QUEUED"


class Order:
    """Order aggregate composing OrderLineItems and managing status flow."""

    def __init__(self, spec: OrderSpec) -> None:
        """Initialize an Order by copying line items into internal storage.

        Args:
            spec: Immutable OrderSpec describing lines and pricing totals.

        Raises:
            ValueError: If identifiers are empty, lines empty, or status
                is not in ``ORDER_STATUSES``.
        """
        if not spec.order_id or not spec.user_id:
            raise ValueError("order_id and user_id must be non-empty.")
        if not spec.lines:
            raise ValueError("Order must contain at least one line item.")
        if spec.status not in ORDER_STATUSES:
            raise ValueError(f"Unsupported order status: {spec.status}")

        self._order_id: str = spec.order_id
        self._user_id: str = spec.user_id
        self._lines: list[OrderLineItem] = list(spec.lines)
        self._subtotal: Money = spec.subtotal
        self._discount: Money = spec.discount
        self._shipping: Money = spec.shipping
        self._total: Money = spec.total
        self._payment_method: str = spec.payment_method
        self._status: str = spec.status

    @property
    def order_id(self) -> str:
        """Return unique order identifier."""
        return self._order_id

    @property
    def user_id(self) -> str:
        """Return owning buyer user identifier."""
        return self._user_id

    @property
    def lines(self) -> tuple[OrderLineItem, ...]:
        """Return an immutable snapshot tuple of composed line items."""
        return tuple(self._lines)

    @property
    def subtotal(self) -> Money:
        """Return order subtotal before coupon discounts and shipping."""
        return self._subtotal

    @property
    def discount(self) -> Money:
        """Return coupon discount applied to the order."""
        return self._discount

    @property
    def shipping(self) -> Money:
        """Return shipping fee charged on the order."""
        return self._shipping

    @property
    def total(self) -> Money:
        """Return final order total."""
        return self._total

    @property
    def payment_method(self) -> str:
        """Return payment method identifier."""
        return self._payment_method

    @property
    def status(self) -> str:
        """Return current fulfillment status."""
        return self._status

    def advance_status(self) -> str:
        """Advance the order to the next status in ``ORDER_STATUSES``.

        Returns:
            The new order status string.

        Raises:
            ValueError: If the order is already at ``DELIVERED``.
        """
        current_idx = ORDER_STATUSES.index(self._status)
        if current_idx >= len(ORDER_STATUSES) - 1:
            raise ValueError("Order has already reached DELIVERED status.")
        self._status = ORDER_STATUSES[current_idx + 1]
        return self._status
