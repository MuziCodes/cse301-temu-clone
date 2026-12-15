"""FastAPI application factory, lifespan wiring, and error handling."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.adt.queue_adt import OrderQueue
from backend.api.admin import router as admin_router
from backend.api.auth import router as auth_router
from backend.api.cart import router as cart_router
from backend.api.coupons import router as coupons_router
from backend.api.deps import AppContainer
from backend.api.diagnostics import router as diagnostics_router
from backend.api.group_buy import router as group_buy_router
from backend.api.orders import router as orders_router
from backend.api.products import router as products_router
from backend.api.wishlist import router as wishlist_router
from backend.concurrency.order_worker import OrderDispatcher
from backend.concurrency.squad_simulator import SquadDropCoordinator
from backend.db.database import DatabaseManager
from backend.db.group_buy_repo import GroupBuyRepository
from backend.db.security import TokenService
from backend.db.seed_data import seed_database
from backend.resilience.exceptions import TemuAppError

_DEFAULT_DB_PATH = Path("data/temu_clone.db")
_FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"


def _mount_static_assets(app: FastAPI) -> None:
    """Mount frontend static asset directories when present."""
    for folder in ("styles", "js", "assets"):
        target = _FRONTEND_DIR / folder
        if target.is_dir():
            app.mount(
                f"/{folder}",
                StaticFiles(directory=str(target)),
                name=f"static-{folder}",
            )


def create_app(
    db_path: Path | None = None,
    start_workers: bool = True,
) -> FastAPI:
    """Create and configure the FastAPI application with lifespan workers."""
    resolved_db = db_path if db_path is not None else _DEFAULT_DB_PATH

    @asynccontextmanager
    async def lifespan(fastapi_app: FastAPI) -> AsyncIterator[None]:
        db = DatabaseManager(resolved_db)
        seed_database(db)
        group_buy_repo = GroupBuyRepository(resolved_db)
        group_buy_repo.seed_default_drops(db)
        squad_coordinator = SquadDropCoordinator(group_buy_repo)
        token_service = TokenService()
        order_queue: OrderQueue[str] = OrderQueue()
        dispatcher = OrderDispatcher(store=db, order_queue=order_queue)
        fastapi_app.state.container = AppContainer(
            db=db,
            token_service=token_service,
            order_queue=order_queue,
            dispatcher=dispatcher,
            group_buy_repo=group_buy_repo,
            squad_coordinator=squad_coordinator,
        )
        if start_workers:
            dispatcher.start()
        try:
            yield
        finally:
            squad_coordinator.stop()
            dispatcher.stop()

    app = FastAPI(
        title="CSE-301 Temu Clone API",
        version="1.1.0",
        lifespan=lifespan,
    )

    @app.exception_handler(TemuAppError)
    async def handle_temu_error(
        _request: Request, exc: TemuAppError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.to_dict(),
        )

    app.include_router(auth_router)
    app.include_router(products_router)
    app.include_router(wishlist_router)
    app.include_router(cart_router)
    app.include_router(coupons_router)
    app.include_router(group_buy_router)
    app.include_router(orders_router)
    app.include_router(admin_router)
    app.include_router(diagnostics_router)

    _mount_static_assets(app)

    @app.get("/", response_model=None)
    def serve_root() -> FileResponse | JSONResponse:
        index_file = _FRONTEND_DIR / "index.html"
        if index_file.is_file():
            return FileResponse(str(index_file))
        return JSONResponse(
            status_code=200,
            content={"status": "ok", "service": "Temu Clone API"},
        )

    return app
