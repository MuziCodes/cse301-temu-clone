"""Authenticated user wishlist API router."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from backend.api.deps import AppContainer, get_container, get_current_user

router = APIRouter(prefix="/api/wishlist", tags=["wishlist"])


@router.get("")
def get_wishlist(
    user: dict[str, Any] = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Return user's wishlist SKUs and hydrated product dicts."""
    skus = container.db.get_wishlist_skus(str(user["user_id"]))
    by_sku = {prod["sku"]: prod for prod in container.db.list_products()}
    items = [by_sku[sku] for sku in skus if sku in by_sku]
    return {"skus": skus, "items": items}


@router.post("/{sku}")
def add_to_wishlist(
    sku: str,
    user: dict[str, Any] = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Add product SKU to authenticated user's wishlist."""
    skus = container.db.add_wishlist(str(user["user_id"]), sku)
    return {"skus": skus}


@router.delete("/{sku}")
def remove_from_wishlist(
    sku: str,
    user: dict[str, Any] = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Remove product SKU from authenticated user's wishlist."""
    skus = container.db.remove_wishlist(str(user["user_id"]), sku)
    return {"skus": skus}
