"""FastAPI app: API routers, first-launch seeding, and the built frontend (frontend/dist) in production."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from app.api import auth, health, stocks, watchlist
from app.api.deps import protected_router
from app.config import FRONTEND_DIST, get_settings
from app.db import session_scope
from app.logging_setup import setup_logging
from app.services.seed import seed_watchlist

log = logging.getLogger(__name__)


def _startup_seed() -> None:
    try:
        with session_scope() as db:
            seed_watchlist(db)
    except Exception:  # noqa: BLE001 - a DB hiccup at boot must not stop the app; /health shows it
        log.exception("startup seeding failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging(settings.log_level, settings.secret_values())
    await run_in_threadpool(_startup_seed)
    app.state.scheduler_running = False  # scheduler arrives in Phase 3
    yield


def create_app(frontend_dist: Path = FRONTEND_DIST) -> FastAPI:
    # Docs live under /api, so they sit behind the session like everything else there.
    app = FastAPI(
        title="Stock Tracker", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None
    )
    docs = protected_router(include_in_schema=False)

    @docs.get("/openapi.json")
    def openapi_json() -> JSONResponse:
        return JSONResponse(app.openapi())

    @docs.get("/docs")
    def swagger():
        return get_swagger_ui_html(openapi_url="/api/openapi.json", title="Stock Tracker API")

    app.include_router(health.router)
    app.include_router(auth.public)
    app.include_router(auth.protected)
    app.include_router(watchlist.router)
    app.include_router(stocks.router)
    app.include_router(docs)

    _mount_frontend(app, frontend_dist)
    return app


def _mount_frontend(app: FastAPI, dist: Path) -> None:
    """Serve the built SPA: real files if present, else index.html (client-side routing)."""

    @app.api_route(
        "/api/{rest:path}",
        methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        include_in_schema=False,
    )
    def api_not_found(rest: str):
        return JSONResponse({"detail": "Not found"}, status_code=404)

    if not (dist / "index.html").is_file():
        log.info("frontend/dist not built; serving API only")
        return

    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")
    root = dist.resolve()

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str, request: Request):
        candidate = (root / full_path).resolve()
        if full_path and candidate.is_file() and candidate.is_relative_to(root):
            return FileResponse(candidate)
        if "." in Path(full_path).name:  # missing asset → real 404, not index.html
            raise HTTPException(404)
        return FileResponse(root / "index.html", headers={"Cache-Control": "no-cache"})


app = create_app()
