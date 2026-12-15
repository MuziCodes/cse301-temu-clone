"""Spin-the-Wheel coupon vault API router."""

from __future__ import annotations

import secrets
from typing import Any

from fastapi import APIRouter, Depends

from backend.api.deps import (
    AppContainer,
    get_container,
    get_current_user,
    get_optional_user,
)
from backend.resilience.exceptions import ResourceNotFoundError

router = APIRouter(prefix="/api/coupons", tags=["coupons"])


def _pick_weighted_index(coupons: list[dict[str, Any]]) -> int:
    weights = [max(1, int(c.get("weight", 1))) for c in coupons]
    total_weight = sum(weights)
    draw = secrets.randbelow(total_weight)
    cumulative = 0
    for idx, weight in enumerate(weights):
        cumulative += weight
        if draw < cumulative:
            return idx
    return 0


@router.get("/vault")
def get_coupon_vault(
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Return all Spin-the-Wheel coupons and user's acquired coupons."""
    wheel_coupons = container.db.list_coupons()
    user_coupons = (
        container.db.list_user_coupons(str(user["user_id"]))
        if user is not None
        else []
    )
    return {"wheel_coupons": wheel_coupons, "user_coupons": user_coupons}


@router.post("/spin")
def spin_coupon_wheel(
    user: dict[str, Any] = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Spin the promotional wheel using CSPRNG secrets.randbelow."""
    wheel_coupons = container.db.list_coupons()
    if not wheel_coupons:
        raise ResourceNotFoundError("No promotional coupons configured.")
    segment_index = _pick_weighted_index(wheel_coupons)
    won_coupon = wheel_coupons[segment_index]
    user_id = str(user["user_id"])
    container.db.grant_user_coupon(user_id, str(won_coupon["code"]))
    user_coupons = container.db.list_user_coupons(user_id)
    return {
        "won_coupon": won_coupon,
        "segment_index": segment_index,
        "user_coupons": user_coupons,
    }
