"""Authentication and session lifecycle API router."""

from __future__ import annotations

import secrets
from typing import Any

from fastapi import APIRouter, Depends, Request, status

from backend.api.deps import (
    AppContainer,
    extract_bearer_token,
    get_container,
    get_current_user,
)
from backend.api.schemas import LoginRequest, RegisterRequest
from backend.db.database import UserCreateSpec
from backend.db.security import hash_password
from backend.resilience.exceptions import AuthenticationError

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _merge_guest_cart_if_present(
    request: Request,
    container: AppContainer,
    user_id: str,
) -> None:
    session_id = request.headers.get("X-Session-Id", "").strip()
    if not session_id:
        return
    guest_cart = container.pop_cart(f"session:{session_id}")
    if guest_cart is None:
        return
    user_cart = container.get_or_create_cart(f"user:{user_id}")
    user_cart.merge_from(guest_cart)


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Register a new buyer account and return a bearer token."""
    digest, salt = hash_password(payload.password)
    user_id = f"usr-{secrets.token_hex(6)}"
    public_user = container.db.create_user(
        UserCreateSpec(
            user_id=user_id,
            email=payload.email,
            full_name=payload.full_name,
            role="buyer",
            factory_name="",
            salt=salt,
            digest=digest,
            wallet_cents=0,
        )
    )
    _merge_guest_cart_if_present(request, container, user_id)
    token_val = container.token_service.create_token(
        user_id=user_id,
        email=str(public_user["email"]),
        role=str(public_user["role"]),
    )
    return {"token": token_val, "user": public_user}


@router.post("/login")
def login(
    payload: LoginRequest,
    request: Request,
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Authenticate an existing buyer or admin and merge guest cart."""
    raw_user = container.db.get_user_by_email(payload.email)
    if raw_user is None:
        raise AuthenticationError("Invalid email or password.")
    domain_user = container.db.to_domain_user(raw_user)
    if not domain_user.verify_password(payload.password):
        raise AuthenticationError("Invalid email or password.")

    user_id = domain_user.user_id
    _merge_guest_cart_if_present(request, container, user_id)
    public_user = container.db.get_public_user_by_id(user_id)
    token_val = container.token_service.create_token(
        user_id=user_id,
        email=domain_user.email,
        role=domain_user.role(),
    )
    return {"token": token_val, "user": public_user}


@router.post("/logout")
def logout(
    request: Request,
    container: AppContainer = Depends(get_container),
) -> dict[str, str]:
    """Revoke current bearer token if provided and acknowledge logout."""
    token_val = extract_bearer_token(request)
    if token_val is not None:
        container.token_service.revoke_token(token_val)
    return {"status": "logged_out"}


@router.get("/me")
def get_me(
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Return the authenticated user's public profile."""
    return {"user": user}
