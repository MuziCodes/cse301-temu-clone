"""Single-command application entrypoint for the CSE-301 Temu Clone."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
import uvicorn

from backend.api.app import create_app

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000


def build_application() -> FastAPI:
    """Ensure local data/checkpoint directories exist and build FastAPI app."""
    Path("data").mkdir(parents=True, exist_ok=True)
    Path("data/checkpoints").mkdir(parents=True, exist_ok=True)
    return create_app(db_path=Path("data/temu_clone.db"), start_workers=True)


def main() -> None:
    """Run the Uvicorn HTTP server with clean worker shutdown safety."""
    app = build_application()
    try:
        uvicorn.run(
            app,
            host=DEFAULT_HOST,
            port=DEFAULT_PORT,
            log_level="info",
        )
    finally:
        container = getattr(app.state, "container", None)
        if container is not None:
            container.dispatcher.stop()


if __name__ == "__main__":
    main()
