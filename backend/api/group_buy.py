"""Group-Buy Factory Drops ('Squad Deals') REST API router."""

from __future__ import annotations

import secrets
import time
from typing import Any

from fastapi import APIRouter, Depends, Request, status

from backend.api.cart import serialize_cart
from backend.api.deps import (
    AppContainer,
    get_container,
    get_current_user,
    get_optional_user,
    resolve_cart_key,
)
from backend.api.schemas import (
    SquadClaimCartRequest,
    SquadDropCreateRequest,
    SquadSimulateWaveRequest,
)
from backend.db.group_buy_repo import NewDropRecord
from backend.domain.money import Money
from backend.resilience.exceptions import (
    OutOfStockError,
    ResourceNotFoundError,
    SquadDropError,
    ValidationError,
)

router = APIRouter(prefix="/api/squad-drops", tags=["squad-drops"])


def _resolve_actor(
    request: Request,
    user: dict[str, Any] | None,
) -> tuple[str, str]:
    """Resolve stable squad member_id and display_name for user or guest."""
    if user is not None:
        return (str(user["user_id"]), str(user["full_name"]))
    session_id = request.headers.get("X-Session-Id", "").strip()
    if session_id:
        short = session_id[-4:].upper()
        return (f"guest:{session_id}", f"Guest #{short}")
    return ("guest:anonymous", "Guest Buyer")


@router.get("")
def list_squad_drops(
    request: Request,
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """List all active Group-Buy Factory Drops with live tier progress."""
    viewer_id, _ = _resolve_actor(request, user)
    drops = container.group_buy_repo.list_drops(viewer_id=viewer_id)
    return {
        "drops": drops,
        "count": len(drops),
        "coordinator": container.squad_coordinator.get_status(),
    }


@router.get("/{drop_id}")
def get_squad_drop(
    drop_id: str,
    request: Request,
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Fetch live details, roster, and unlocked tier for one Squad Drop."""
    viewer_id, _ = _resolve_actor(request, user)
    campaign = container.group_buy_repo.get_campaign(drop_id)
    return {"drop": campaign.to_dict(viewer_id=viewer_id)}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_squad_drop(
    payload: SquadDropCreateRequest,
    user: dict[str, Any] = Depends(get_current_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Launch a new Group-Buy Factory Drop for any in-stock catalog SKU."""
    product = container.db.get_product(payload.sku)
    if product is None:
        raise ResourceNotFoundError(f"Product '{payload.sku}' not found.")
    if int(product["stock"]) <= 0:
        raise OutOfStockError(
            f"Product '{payload.sku}' is out of stock for Squad Drops."
        )

    drop_id = f"SQD-{secrets.token_hex(3).upper()}"
    expires_epoch = int(time.time()) + 12 * 3600
    created = container.group_buy_repo.create_drop(
        NewDropRecord(
            drop_id=drop_id,
            sku=str(product["sku"]),
            title=str(product["title"]),
            manufacturer=str(product["manufacturer"]),
            original_cents=int(product["original_cents"]),
            base_cents=int(product["effective_cents"]),
            max_slots=payload.max_slots,
            expires_epoch=expires_epoch,
            image_path=str(product["image_path"]),
            creator_id=str(user["user_id"]),
            creator_name=str(user["full_name"]),
        )
    )
    return {"drop": created}


@router.post("/{drop_id}/join")
def join_squad_drop(
    drop_id: str,
    request: Request,
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Reserve a thread-safe buyer slot in the specified Squad Drop."""
    member_id, display_name = _resolve_actor(request, user)
    updated = container.squad_coordinator.join_drop(
        drop_id=drop_id,
        member_id=member_id,
        display_name=display_name,
        is_simulated=False,
    )
    return {"drop": updated}


@router.post("/{drop_id}/simulate-wave")
def simulate_squad_wave(
    drop_id: str,
    request: Request,
    payload: SquadSimulateWaveRequest | None = None,
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Trigger a Lab 7 daemon thread simulating teammates joining live."""
    req = payload if payload is not None else SquadSimulateWaveRequest()
    result = container.squad_coordinator.simulate_wave(
        drop_id=drop_id,
        count=req.count,
        delay_seconds=req.delay_seconds,
        sync=req.sync,
    )
    viewer_id, _ = _resolve_actor(request, user)
    campaign = container.group_buy_repo.get_campaign(drop_id)
    result["drop"] = campaign.to_dict(viewer_id=viewer_id)
    return result


@router.post("/{drop_id}/claim-to-cart")
def claim_squad_drop_to_cart(
    drop_id: str,
    request: Request,
    payload: SquadClaimCartRequest | None = None,
    user: dict[str, Any] | None = Depends(get_optional_user),
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Lock the currently unlocked Squad Deal wholesale price into Cart."""
    req = payload if payload is not None else SquadClaimCartRequest()
    viewer_id, _ = _resolve_actor(request, user)
    campaign = container.group_buy_repo.get_campaign(drop_id)
    if not campaign.has_member(viewer_id):
        raise SquadDropError(
            "Join this Squad Drop first before claiming its wholesale price."
        )

    product = container.db.get_product(campaign.sku)
    if product is None:
        raise ResourceNotFoundError(f"Product '{campaign.sku}' not found.")
    if req.quantity > int(product["stock"]):
        raise OutOfStockError(
            f"Requested quantity exceeds stock for '{campaign.sku}'."
        )

    discount_pct, tier_label, _ = campaign.unlocked_tier()
    squad_price: Money = campaign.unlocked_unit_price()
    variant_label = (
        f"Squad Drop (-{discount_pct}% {tier_label})"
        if discount_pct > 0 and tier_label is not None
        else f"Squad Drop ({drop_id})"
    )

    cart_key = resolve_cart_key(request, user)
    cart = container.get_or_create_cart(cart_key)
    try:
        cart.add_item(
            name=str(product["title"]),
            price=squad_price,
            quantity=req.quantity,
            sku=str(product["sku"]),
            variant=variant_label,
        )
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc

    return {
        "drop": campaign.to_dict(viewer_id=viewer_id),
        "claimed_unit_cents": squad_price.cents,
        "claimed_discount_pct": discount_pct,
        "cart": serialize_cart(cart, container.db),
    }
