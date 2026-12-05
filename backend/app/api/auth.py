from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import protected_router
from app.config import get_settings
from app.db import get_db
from app.security import (
    FAILED_WINDOW,
    MAX_FAILED_ATTEMPTS,
    clear_session_cookie,
    client_ip,
    issue_session_cookie,
    password_matches,
    recent_failures,
    record_attempt,
)

public = APIRouter(prefix="/api/auth", tags=["auth"])
protected = protected_router(tags=["auth"])


class LoginIn(BaseModel):
    password: str = Field(min_length=1, max_length=256)


@public.post("/login", status_code=status.HTTP_204_NO_CONTENT)
def login(
    body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)
) -> None:
    settings = get_settings()
    ip = client_ip(request)
    if recent_failures(db, ip) >= MAX_FAILED_ATTEMPTS:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many failed attempts. Try again later.",
            headers={"Retry-After": str(int(FAILED_WINDOW.total_seconds()))},
        )
    ok = password_matches(body.password, settings)
    record_attempt(db, ip, ok)
    if not ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong password")
    issue_session_cookie(response, request, settings)


@protected.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    clear_session_cookie(response)


@protected.get("/auth/me")
def me() -> dict:
    return {"authenticated": True}
