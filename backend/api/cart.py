"""Shopping cart and Lab 8 dual-stack undo/redo API router."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Query, Request

from backend.api.deps import (
    AppContainer,
    get_container,
    get_optional_user,
    resolve_cart_key,
)
from backend.api.schemas import (
    ApplyCouponRequest,
    CartAddItemRequest,
    CartUpdateQtyRequest,
)
from backend.db.database import DatabaseManager
from backend.domain.cart import ShoppingCart
from backend.domain.functional_pipeline import (
    CartLineSnapshot,
    compute_checkout_summary,
)
from backend.domain.money import Money
from backend.resilience.exceptions import (
    InvalidCouponError,
    OutOfStockError,
    ResourceNotFoundError,
    ValidationError,
)

router = APIRouter(prefix="/api/cart", tags=["cart"])


def build_cart_lines_and_pricing(
    cart: ShoppingCart,
    db: DatabaseManager,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Hydrate cart items and compute Lab 4 checkout PricingSummary."""
    snapshots = cart.items_snapshot()
    products_by_sku = {p["sku"]: p for p in db.list_products()}
    line_snaps: list[CartLineSnapshot] = []
    serialized_items: list[dict[str, Any]] = []

    for entry in snapshots:
        prod = products_by_sku.get(entry.sku)
        original_cents = (
            int(prod["original_cents"])
            if prod is not None
            else entry.unit_price_cents
        )
        standard_cents = (
            int(prod["effective_cents"])
            if prod is not None
            else entry.unit_price_cents
        )
        squad_savings_cents = (
            max(0, standard_cents - entry.unit_price_cents)
            if entry.variant.startswith("Squad Drop")
            else 0
        )
        image_path = (
            str(prod["image_path"])
            if prod is not None
            else "/assets/products/electronics.svg"
        )
        line_snaps.append(
            CartLineSnapshot(
                sku=entry.sku,
                title=entry.name,
                original_cents=original_cents,
                unit_cents=entry.unit_price_cents,
                quantity=entry.quantity,
                squad_savings_cents=squad_savings_cents,
            )
        )
        serialized_items.append(
            {
                "sku": entry.sku,
                "name": entry.name,
                "variant": entry.variant,
                "unit_price_cents": entry.unit_price_cents,
                "original_cents": original_cents,
                "squad_savings_cents": squad_savings_cents,
                "quantity": entry.quantity,
                "line_total_cents": entry.unit_price_cents * entry.quantity,
                "image_path": image_path,
            }
        )

    coupon_rule = (
        db.get_coupon(cart.applied_coupon_code)
        if cart.applied_coupon_code is not None
        else None
    )
    summary = compute_checkout_summary(line_snaps, coupon=coupon_rule)
    return serialized_items, asdict(summary)


def serialize_cart(
    cart: ShoppingCart,
    db: DatabaseManager,
    performed: bool | None = None,
) -> dict[str, Any]:
    """Serialize ShoppingCart items, pricing summary, and undo/redo depths."""
    items, pricing = build_cart_lines_and_pricing(cart, db)
    undo_depth, redo_depth = cart.history_depth()
    payload: dict[str, Any] = {
        "items": items,
        "item_count": cart.get_item_count(),
        "applied_coupon_code": cart.applied_coupon_code,
        "pricing": pricing,
        "undo_depth": undo_depth,
        "redo_depth": redo_depth,
        "can_undo": cart.can_undo(),
        "can_redo": cart.can_redo(),
    }
    if performed is not None:
        payload["performed"] = performed
    return payload


@router.get("")
def get_cart(
    request: Request,
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Return current cart items, pricing breakdown, and undo/redo depths."""
    cart_key = resolve_cart_key(request, user)
    cart = container.get_or_create_cart(cart_key)
    return serialize_cart(cart, container.db)


@router.post("/items")
def add_cart_item(
    payload: CartAddItemRequest,
    request: Request,
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Add a product variant to the active cart."""
    product = container.db.get_product(payload.sku)
    if product is None:
        raise ResourceNotFoundError(f"Product '{payload.sku}' not found.")
    if payload.quantity > int(product["stock"]):
        raise OutOfStockError(
            f"Requested quantity exceeds stock for '{payload.sku}'."
        )

    cart_key = resolve_cart_key(request, user)
    cart = container.get_or_create_cart(cart_key)
    try:
        cart.add_item(
            name=str(product["title"]),
            price=Money(int(product["effective_cents"])),
            quantity=payload.quantity,
            sku=str(product["sku"]),
            variant=payload.variant,
        )
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    return serialize_cart(cart, container.db)


@router.patch("/items/{sku}")
def update_cart_item(
    sku: str,
    payload: CartUpdateQtyRequest,
    request: Request,
    variant: str | None = Query(default=None),
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Update quantity of a cart item (keyed by SKU and optional variant)."""
    product = container.db.get_product(sku)
    if product is not None and payload.quantity > int(product["stock"]):
        raise OutOfStockError(
            f"Requested quantity exceeds stock for '{sku}'."
        )

    cart_key = resolve_cart_key(request, user)
    cart = container.get_or_create_cart(cart_key)
    try:
        cart.update_quantity(sku, payload.quantity, variant=variant)
    except KeyError as exc:
        raise ResourceNotFoundError(str(exc)) from exc
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    return serialize_cart(cart, container.db)


@router.delete("/items/{sku}")
def remove_cart_item(
    sku: str,
    request: Request,
    variant: str | None = Query(default=None),
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Remove an item (optionally scoped by variant) from the cart."""
    cart_key = resolve_cart_key(request, user)
    cart = container.get_or_create_cart(cart_key)
    try:
        cart.remove_item(sku, variant=variant)
    except KeyError as exc:
        raise ResourceNotFoundError(str(exc)) from exc
    return serialize_cart(cart, container.db)


@router.post("/undo")
def undo_cart(
    request: Request,
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Undo the most recent cart mutation using Lab 8 Stack ADT."""
    cart_key = resolve_cart_key(request, user)
    cart = container.get_or_create_cart(cart_key)
    performed = cart.undo()
    return serialize_cart(cart, container.db, performed=performed)


@router.post("/redo")
def redo_cart(
    request: Request,
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Redo the most recently undone cart mutation using Lab 8 Stack ADT."""
    cart_key = resolve_cart_key(request, user)
    cart = container.get_or_create_cart(cart_key)
    performed = cart.redo()
    return serialize_cart(cart, container.db, performed=performed)


@router.post("/apply-coupon")
def apply_coupon(
    payload: ApplyCouponRequest,
    request: Request,
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Validate and apply a promotional coupon code to the cart."""
    code = payload.code.strip().upper()
    coupon = container.db.get_coupon(code)
    if coupon is None:
        raise InvalidCouponError(f"Coupon '{code}' is not valid.")

    cart_key = resolve_cart_key(request, user)
    cart = container.get_or_create_cart(cart_key)
    if cart.get_item_count() == 0:
        raise InvalidCouponError("Cannot apply a coupon to an empty cart.")

    subtotal_cents = cart.get_total_money().cents
    if subtotal_cents < coupon.min_spend_cents:
        raise InvalidCouponError(
            f"Coupon '{code}' requires minimum spend of "
            f"${coupon.min_spend_cents / 100:.2f}."
        )

    cart.set_applied_coupon(coupon.code)
    return serialize_cart(cart, container.db)
