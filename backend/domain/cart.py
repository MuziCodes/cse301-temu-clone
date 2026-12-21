"""ShoppingCart domain model with variant keying and Lab 8 Undo/Redo."""

from dataclasses import dataclass
import math

from backend.adt.stack_adt import CartUndoRedoManager
from backend.domain.money import Money


@dataclass(frozen=True)
class CartItemEntry:
    """Immutable snapshot of a single line item in the shopping cart."""

    sku: str
    name: str
    unit_price_cents: int
    quantity: int
    variant: str = "Standard"


@dataclass(frozen=True)
class _CartStateSnapshot:
    """Immutable full-cart state stored on undo/redo stacks."""

    items: tuple[tuple[str, CartItemEntry], ...]
    discount_pct: float
    applied_coupon_code: str | None


class ShoppingCart:
    """Mutable shopping cart supporting variants, discounts, merge, undo/redo.
    """

    def __init__(self) -> None:
        """Initialize an empty ShoppingCart with dual-stack history."""
        self._items: dict[str, CartItemEntry] = {}
        self._discount_pct: float = 0.0
        self._applied_coupon_code: str | None = None
        self._history: CartUndoRedoManager[_CartStateSnapshot] = (
            CartUndoRedoManager()
        )

    def _current_snapshot(self) -> _CartStateSnapshot:
        """Capture an immutable snapshot of current cart state."""
        return _CartStateSnapshot(
            items=tuple(self._items.items()),
            discount_pct=self._discount_pct,
            applied_coupon_code=self._applied_coupon_code,
        )

    def _restore_snapshot(self, snapshot: _CartStateSnapshot) -> None:
        """Restore cart state from an immutable snapshot."""
        self._items = dict(snapshot.items)
        self._discount_pct = snapshot.discount_pct
        self._applied_coupon_code = snapshot.applied_coupon_code

    @staticmethod
    def _to_cents(price: float | Money) -> int:
        """Validate and convert price input into positive integer cents."""
        if isinstance(price, Money):
            cents = price.cents
        elif isinstance(price, (int, float)) and not isinstance(price, bool):
            numeric = float(price)
            if not math.isfinite(numeric):
                raise ValueError("Item price must be finite.")
            if numeric <= 0:
                raise ValueError("Item price must be greater than zero.")
            cents = round(numeric * 100)
        else:
            raise TypeError("Price must be a float, int, or Money instance.")
        if cents <= 0:
            raise ValueError("Item price must be greater than zero.")
        return cents

    def _resolve_key(
        self, name_or_sku: str, variant: str | None = None
    ) -> str:
        """Resolve dictionary key from SKU/name and optional variant."""
        if variant is not None:
            key = f"{name_or_sku}::{variant}"
            if key not in self._items:
                raise KeyError(
                    f"Cart item '{name_or_sku}' ({variant}) not found."
                )
            return key

        if name_or_sku in self._items:
            return name_or_sku

        standard_key = f"{name_or_sku}::Standard"
        if standard_key in self._items:
            return standard_key

        for key, entry in self._items.items():
            if name_or_sku in (entry.sku, entry.name):
                return key

        raise KeyError(f"Cart item '{name_or_sku}' not found.")

    def add_item(
        self,
        name: str,
        price: float | Money,
        quantity: int = 1,
        sku: str | None = None,
        variant: str = "Standard",
    ) -> None:
        """Add or increment a variant-keyed item and record undo history."""
        if not isinstance(name, str):
            raise TypeError("Item name must be a string.")
        if not name or not name.strip():
            raise ValueError("Item name must be non-empty.")
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise ValueError("Quantity must be a positive integer.")
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")

        unit_price_cents = self._to_cents(price)
        item_sku = sku.strip() if sku is not None and sku.strip() else name
        variant_name = variant.strip() if variant.strip() else "Standard"
        key = f"{item_sku}::{variant_name}"

        self._history.record_state(self._current_snapshot())
        if key in self._items:
            existing = self._items[key]
            self._items[key] = CartItemEntry(
                sku=existing.sku,
                name=name,
                unit_price_cents=unit_price_cents,
                quantity=existing.quantity + quantity,
                variant=variant_name,
            )
        else:
            self._items[key] = CartItemEntry(
                sku=item_sku,
                name=name,
                unit_price_cents=unit_price_cents,
                quantity=quantity,
                variant=variant_name,
            )

    def remove_item(
        self, name_or_sku: str, variant: str | None = None
    ) -> None:
        """Remove an existing item entry and record undo history."""
        key = self._resolve_key(name_or_sku, variant)
        self._history.record_state(self._current_snapshot())
        del self._items[key]

    def update_quantity(
        self,
        name_or_sku: str,
        quantity: int,
        variant: str | None = None,
    ) -> None:
        """Update item quantity to a positive integer and record history."""
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise ValueError("Quantity must be a positive integer.")
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")

        key = self._resolve_key(name_or_sku, variant)
        self._history.record_state(self._current_snapshot())
        existing = self._items[key]
        self._items[key] = CartItemEntry(
            sku=existing.sku,
            name=existing.name,
            unit_price_cents=existing.unit_price_cents,
            quantity=quantity,
            variant=existing.variant,
        )

    def apply_discount(self, percentage: float) -> None:
        """Apply a percentage discount in [0, 100] to the cart total."""
        if isinstance(percentage, bool) or not isinstance(
            percentage, (int, float)
        ):
            raise ValueError("Discount percentage must be numeric.")
        pct = float(percentage)
        if not 0.0 <= pct <= 100.0:
            raise ValueError("Discount percentage must be between 0 and 100.")
        self._discount_pct = pct

    @property
    def applied_coupon_code(self) -> str | None:
        """Return currently applied coupon code, if any."""
        return self._applied_coupon_code

    def set_applied_coupon(self, code: str | None) -> None:
        """Store or clear the active coupon code on the cart."""
        if code is None:
            self._applied_coupon_code = None
        else:
            cleaned = code.strip().upper()
            self._applied_coupon_code = cleaned if cleaned else None

    def get_total_money(self) -> Money:
        """Compute total Money after applying the cart discount."""
        subtotal_cents = sum(
            entry.unit_price_cents * entry.quantity
            for entry in self._items.values()
        )
        subtotal = Money(subtotal_cents)
        if self._discount_pct > 0.0:
            return subtotal.apply_percent(self._discount_pct)
        return subtotal

    def get_total(self) -> float:
        """Return cart total in dollars as a float."""
        return self.get_total_money().to_float()

    def get_item_count(self) -> int:
        """Return total unit count across all cart line items."""
        return sum(entry.quantity for entry in self._items.values())

    def items_snapshot(self) -> tuple[CartItemEntry, ...]:
        """Return immutable tuple snapshot of current cart line entries."""
        return tuple(self._items.values())

    def clear(self) -> None:
        """Remove all items and reset discount/coupon, recording history."""
        if (
            self._items
            or self._discount_pct != 0.0
            or self._applied_coupon_code is not None
        ):
            self._history.record_state(self._current_snapshot())
        self._items.clear()
        self._discount_pct = 0.0
        self._applied_coupon_code = None

    def merge_from(self, other: "ShoppingCart") -> None:
        """Merge line items from ``other`` cart into this cart."""
        other_items = other.items_snapshot()
        if not other_items and other.applied_coupon_code is None:
            return
        self._history.record_state(self._current_snapshot())
        for entry in other_items:
            key = f"{entry.sku}::{entry.variant}"
            if key in self._items:
                existing = self._items[key]
                self._items[key] = CartItemEntry(
                    sku=existing.sku,
                    name=existing.name,
                    unit_price_cents=existing.unit_price_cents,
                    quantity=existing.quantity + entry.quantity,
                    variant=existing.variant,
                )
            else:
                self._items[key] = entry
        if (
            self._applied_coupon_code is None
            and other.applied_coupon_code is not None
        ):
            self._applied_coupon_code = other.applied_coupon_code

    def undo(self) -> bool:
        """Revert the cart to the previous recorded state."""
        previous = self._history.undo(self._current_snapshot())
        if previous is None:
            return False
        self._restore_snapshot(previous)
        return True

    def redo(self) -> bool:
        """Reapply a previously undone cart state."""
        nxt = self._history.redo(self._current_snapshot())
        if nxt is None:
            return False
        self._restore_snapshot(nxt)
        return True

    def can_undo(self) -> bool:
        """Return True when an undo state is available."""
        return self._history.can_undo()

    def can_redo(self) -> bool:
        """Return True when a redo state is available."""
        return self._history.can_redo()

    def history_depth(self) -> tuple[int, int]:
        """Return ``(undo_depth, redo_depth)`` tuple."""
        return self._history.undo_depth(), self._history.redo_depth()

    def __len__(self) -> int:
        """Return total quantity of items in the cart."""
        return self.get_item_count()

    def __add__(self, other: "ShoppingCart") -> "ShoppingCart":
        """Combine two carts into a new ShoppingCart without mutating inputs.
        """
        if not isinstance(other, ShoppingCart):
            return NotImplemented
        combined = ShoppingCart()
        for entry in self.items_snapshot():
            key = f"{entry.sku}::{entry.variant}"
            combined._items[key] = entry
        for entry in other.items_snapshot():
            key = f"{entry.sku}::{entry.variant}"
            if key in combined._items:
                existing = combined._items[key]
                combined._items[key] = CartItemEntry(
                    sku=existing.sku,
                    name=existing.name,
                    unit_price_cents=existing.unit_price_cents,
                    quantity=existing.quantity + entry.quantity,
                    variant=existing.variant,
                )
            else:
                combined._items[key] = entry
        combined._applied_coupon_code = (
            self._applied_coupon_code or other._applied_coupon_code
        )
        return combined
