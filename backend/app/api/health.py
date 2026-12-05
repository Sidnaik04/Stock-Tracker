from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.db import db_ok

router = APIRouter(tags=["health"])


@router.get("/health")
def health(request: Request) -> JSONResponse:
    """No auth. Exposes no secrets. Scheduler fields are filled in from Phase 3."""
    ok = db_ok()
    body = {
        "status": "ok" if ok else "degraded",
        "db": ok,
        "scheduler_running": bool(getattr(request.app.state, "scheduler_running", False)),
        "last_worker_run": None,
    }
    return JSONResponse(body, status_code=200 if ok else 503)
