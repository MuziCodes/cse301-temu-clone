"""Manufacturer / Admin RBAC catalog and order management router."""

from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, Depends, status

from backend.api.deps import AppContainer, get_container, require_admin
from backend.api.schemas import (
    AdminProductCreateRequest,
    AdminProductUpdateRequest,
)
from backend.db.database import ProductRecordSpec
from backend.resilience.exceptions import (
    ResourceNotFoundError,
    ValidationError,
)

router = APIRouter(prefix="/api/admin", tags=["admin"])

_VALID_SVG_ROOTS = {
    "electronics",
    "home-kitchen",
    "fashion",
    "beauty",
    "tools",
    "sports",
    "toys",
    "office",
}


def _default_image_for_category(category_slug: str) -> str:
    root = category_slug.split("/", 1)[0].strip().lower()
    if root in _VALID_SVG_ROOTS:
        return f"/assets/products/{root}.svg"
    return "/assets/products/electronics.svg"


@router.post("/products", status_code=status.HTTP_201_CREATED)
def create_admin_product(
    payload: AdminProductCreateRequest,
    _admin: dict[str, Any] = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Create a new factory-direct catalog product (admin only)."""
    image_path = (
        payload.image_path.strip()
        if payload.image_path and payload.image_path.strip()
        else _default_image_for_category(payload.category_slug)
    )
    variants = (
        tuple(v.strip() for v in payload.variants if v.strip())
        if payload.variants
        else ("Standard",)
    )
    expires_epoch = (
        payload.expires_epoch
        if payload.expires_epoch > 0
        else int(time.time()) + 86_400 * 7
    )
    product = container.db.create_product(
        ProductRecordSpec(
            sku=payload.sku.strip(),
            title=payload.title.strip(),
            description=payload.description.strip(),
            category_slug=payload.category_slug.strip(),
            manufacturer=payload.manufacturer.strip(),
            original_cents=payload.original_cents,
            base_cents=payload.base_cents,
            is_flash_deal=payload.is_flash_deal,
            flash_discount_pct=payload.flash_discount_pct,
            expires_epoch=expires_epoch if payload.is_flash_deal else 0,
            stock=payload.stock,
            rating=4.8,
            sold_count=0,
            variants=variants,
            image_path=image_path,
        )
    )
    return {"product": product}


@router.patch("/products/{sku}")
def update_admin_product(
    sku: str,
    payload: AdminProductUpdateRequest,
    _admin: dict[str, Any] = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Update product pricing, stock, or metadata (admin only)."""
    updates = payload.model_dump(exclude_none=True)
    product = container.db.update_product(sku, updates)
    return {"product": product}


@router.delete("/products/{sku}")
def delete_admin_product(
    sku: str,
    _admin: dict[str, Any] = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict[str, str]:
    """Delete a catalog product by SKU (admin only)."""
    container.db.delete_product(sku)
    return {"deleted_sku": sku}


@router.get("/orders")
def list_admin_orders(
    _admin: dict[str, Any] = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """List all platform orders (admin only)."""
    return {"orders": container.db.list_all_orders()}


@router.post("/orders/{order_id}/advance")
def advance_admin_order(
    order_id: str,
    _admin: dict[str, Any] = Depends(require_admin),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Manually advance an order to its next fulfillment status."""
    existing = container.db.get_order(order_id)
    if existing is None:
        raise ResourceNotFoundError(f"Order '{order_id}' not found.")
    next_status = container.db.advance_order_status(order_id)
    if next_status is None:
        raise ValidationError(
            f"Order '{order_id}' cannot advance beyond {existing['status']}."
        )
    updated = container.db.get_order(order_id)
    return {"order": updated}
