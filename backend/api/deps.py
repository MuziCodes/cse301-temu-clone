"""Shared FastAPI application container, auth dependencies, and helpers."""

from __future__ import annotations

import threading
from typing import Any

from fastapi import Depends, Request

from backend.adt.queue_adt import OrderQueue
from backend.adt.sparse_matrix_adt import SparseMatrix
from backend.concurrency.order_worker import OrderDispatcher
from backend.concurrency.squad_simulator import SquadDropCoordinator
from backend.db.database import DatabaseManager
from backend.db.group_buy_repo import GroupBuyRepository
from backend.db.security import TokenService
from backend.domain.cart import ShoppingCart
from backend.resilience.exceptions import (
    AuthenticationError,
    AuthorizationError,
)


class AppContainer:
    """Application-scoped dependency container stored on ``app.state``."""

    def __init__(
        self,
        db: DatabaseManager,
        token_service: TokenService,
        order_queue: OrderQueue[str],
        dispatcher: OrderDispatcher,
        group_buy_repo: GroupBuyRepository,
        squad_coordinator: SquadDropCoordinator,
    ) -> None:
        """Initialize service singletons and thread-safe cart registry."""
        self.db = db
        self.token_service = token_service
        self.order_queue = order_queue
        self.dispatcher = dispatcher
        self.group_buy_repo = group_buy_repo
        self.squad_coordinator = squad_coordinator
        self._carts: dict[str, ShoppingCart] = {}
        self._cart_lock = threading.Lock()

    def get_or_create_cart(self, cart_key: str) -> ShoppingCart:
        """Return existing ShoppingCart for ``cart_key`` or create one."""
        with self._cart_lock:
            cart = self._carts.get(cart_key)
            if cart is None:
                cart = ShoppingCart()
                self._carts[cart_key] = cart
            return cart

    def pop_cart(self, cart_key: str) -> ShoppingCart | None:
        """Remove and return cart for ``cart_key`` if present."""
        with self._cart_lock:
            return self._carts.pop(cart_key, None)

    def cart_adt_stats(self) -> dict[str, Any]:
        """Inspect active carts and Lab 8 dual-stack undo/redo depths."""
        with self._cart_lock:
            total_undo = 0
            total_redo = 0
            total_items = 0
            for cart in self._carts.values():
                undo_d, redo_d = cart.history_depth()
                total_undo += undo_d
                total_redo += redo_d
                total_items += len(cart)
            return {
                "active_carts": len(self._carts),
                "total_cart_units": total_items,
                "total_undo_depth": total_undo,
                "total_redo_depth": total_redo,
            }


def get_container(request: Request) -> AppContainer:
    """Retrieve AppContainer from FastAPI application state."""
    container: AppContainer = request.app.state.container
    return container


def extract_bearer_token(request: Request) -> str | None:
    """Extract bearer token string from Authorization header if present."""
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None
    token_val = auth_header[7:].strip()
    return token_val if token_val else None


def get_optional_user(
    request: Request,
    container: AppContainer = Depends(get_container),
) -> dict[str, Any] | None:
    """Resolve authenticated public user dict if valid Bearer token exists."""
    token_val = extract_bearer_token(request)
    if token_val is None:
        return None
    claims = container.token_service.verify_token(token_val)
    if claims is None:
        return None
    user_id = claims.get("sub")
    if not isinstance(user_id, str):
        return None
    return container.db.get_public_user_by_id(user_id)


def get_current_user(
    request: Request,
    container: AppContainer = Depends(get_container),
) -> dict[str, Any]:
    """Require an authenticated user or raise AuthenticationError (401)."""
    user = get_optional_user(request=request, container=container)
    if user is None:
        raise AuthenticationError("Authentication required.")
    return user


def require_admin(
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Require a manufacturer admin role or raise AuthorizationError (403)."""
    if user.get("role") != "admin":
        raise AuthorizationError("Manufacturer admin privileges required.")
    return user


def resolve_cart_key(request: Request, user: dict[str, Any] | None) -> str:
    """Determine stable cart registry key from user ID or X-Session-Id."""
    if user is not None:
        return f"user:{user['user_id']}"
    session_id = request.headers.get("X-Session-Id", "").strip()
    if session_id:
        return f"session:{session_id}"
    return "session:anonymous"


def build_rating_sparse_matrix(
    db: DatabaseManager,
) -> tuple[SparseMatrix, dict[str, int], list[str]]:
    """Build a Lab 8 SparseMatrix from persisted user_product_ratings."""
    products = db.list_products()
    skus = [str(prod["sku"]) for prod in products]
    sku_to_col = {sku: idx for idx, sku in enumerate(skus)}

    ratings = db.list_all_ratings()
    user_ids = sorted({user_id for user_id, _, _ in ratings})
    user_to_row = {uid: idx for idx, uid in enumerate(user_ids)}

    rows = max(len(user_ids), 1)
    cols = max(len(skus), 1)
    matrix = SparseMatrix(rows=rows, cols=cols)
    for uid, sku, score in ratings:
        row_idx = user_to_row.get(uid)
        col_idx = sku_to_col.get(sku)
        if row_idx is not None and col_idx is not None:
            matrix.set(row_idx, col_idx, score)
    return matrix, user_to_row, skus
