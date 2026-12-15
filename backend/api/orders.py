"""Checkout and order lifecycle API router."""

from __future__ import annotations

from dataclasses import asdict
import secrets
from typing import Any

from fastapi import APIRouter, Depends, status

from backend.api.cart import build_cart_lines_and_pricing
from backend.api.deps import AppContainer, get_container, get_current_user
from backend.api.schemas import CheckoutRequest
from backend.db.database import OrderLinePersist, OrderPersistSpec
from backend.domain.money import Money
from backend.domain.orders import Order, OrderLineItem, OrderSpec
from backend.domain.payment import (
    CardPaymentProcessor,
    CashOnDeliveryProcessor,
    PaymentProcessor,
    TemuWalletProcessor,
)
from backend.resilience.exceptions import (
    AuthorizationError,
    PaymentGatewayError,
    ResourceNotFoundError,
    ValidationError,
)

router = APIRouter(prefix="/api/orders", tags=["orders"])


def _select_payment_processor(
    method: str,
    card_number: str | None,
    wallet_cents: int,
) -> PaymentProcessor:
    normalized = method.strip().lower()
    if normalized == "wallet":
        return TemuWalletProcessor(Money(wallet_cents))
    if normalized == "card":
        try:
            return CardPaymentProcessor(card_number or "")
        except ValueError as exc:
            raise PaymentGatewayError(str(exc)) from exc
    if normalized == "cod":
        return CashOnDeliveryProcessor()
    raise ValidationError(f"Unsupported payment method: '{method}'.")


@router.post("/checkout", status_code=status.HTTP_201_CREATED)
def checkout_order(
    payload: CheckoutRequest,
    user: dict[str, Any] = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Validate cart, process polymorphic payment, persist order, enqueue."""
    user_id = str(user["user_id"])
    cart = container.get_or_create_cart(f"user:{user_id}")
    cart_entries = cart.items_snapshot()
    if not cart_entries:
        raise ValidationError("Cannot checkout with an empty shopping cart.")

    _, pricing = build_cart_lines_and_pricing(cart, container.db)
    order_id = f"ORD-{secrets.token_hex(5).upper()}"

    fresh_user = container.db.get_public_user_by_id(user_id)
    wallet_cents = (
        int(fresh_user["wallet_cents"]) if fresh_user is not None else 0
    )
    processor = _select_payment_processor(
        payload.payment_method, payload.card_number, wallet_cents
    )
    total_cents = int(pricing["final_total_cents"])
    try:
        receipt = processor.process(Money(total_cents), order_id)
    except ValueError as exc:
        raise PaymentGatewayError(str(exc)) from exc

    domain_lines = tuple(
        OrderLineItem(
            sku=entry.sku,
            title=entry.name,
            unit_price_cents=entry.unit_price_cents,
            quantity=entry.quantity,
            variant=entry.variant,
        )
        for entry in cart_entries
    )
    domain_order = Order(
        OrderSpec(
            order_id=order_id,
            user_id=user_id,
            lines=domain_lines,
            subtotal=Money(int(pricing["subtotal_cents"])),
            discount=Money(int(pricing["coupon_discount_cents"])),
            shipping=Money(int(pricing["shipping_cents"])),
            total=Money(total_cents),
            payment_method=receipt.method,
            status="QUEUED",
        )
    )

    persist_lines = tuple(
        OrderLinePersist(
            sku=line.sku,
            title=line.title,
            variant=line.variant,
            unit_cents=line.unit_price_cents,
            quantity=line.quantity,
        )
        for line in domain_order.lines
    )
    persisted_order = container.db.place_order_atomic(
        OrderPersistSpec(
            order_id=domain_order.order_id,
            user_id=domain_order.user_id,
            status=domain_order.status,
            payment_method=domain_order.payment_method,
            payment_ref=receipt.transaction_id,
            shipping_address=payload.shipping_address.model_dump(),
            coupon_code=pricing["applied_coupon"],
            subtotal_cents=domain_order.subtotal.cents,
            discount_cents=domain_order.discount.cents,
            shipping_cents=domain_order.shipping.cents,
            total_cents=domain_order.total.cents,
            lines=persist_lines,
        )
    )

    cart.clear()
    container.dispatcher.enqueue_order(order_id)
    return {"order": persisted_order, "receipt": asdict(receipt)}


@router.get("")
def list_my_orders(
    user: dict[str, Any] = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """List orders belonging to the authenticated buyer."""
    orders = container.db.list_orders_for_user(str(user["user_id"]))
    return {"orders": orders}


@router.get("/{order_id}")
def get_order_detail(
    order_id: str,
    user: dict[str, Any] = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Fetch order details when owned by the user or an admin."""
    order = container.db.get_order(order_id)
    if order is None:
        raise ResourceNotFoundError(f"Order '{order_id}' not found.")
    if (
        str(order["user_id"]) != str(user["user_id"])
        and user.get("role") != "admin"
    ):
        raise AuthorizationError("Not authorized to view this order.")
    return {"order": order}
