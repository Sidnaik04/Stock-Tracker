"""Single-password auth with a signed, httpOnly session cookie and a per-IP login rate limit."""

import hmac
import time
from datetime import timedelta

from fastapi import HTTPException, Request, Response, status
from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models import LoginAttempt
from app.models.base import utcnow

COOKIE_NAME = "st_session"
MAX_FAILED_ATTEMPTS = 5
FAILED_WINDOW = timedelta(minutes=15)


def _serializer(settings: Settings) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(settings.session_secret.get_secret_value(), salt="st-session")


def password_matches(candidate: str, settings: Settings) -> bool:
    return hmac.compare_digest(
        candidate.encode(), settings.app_password.get_secret_value().encode()
    )


def issue_session_cookie(response: Response, request: Request, settings: Settings) -> None:
    token = _serializer(settings).dumps({"v": 1, "iat": int(time.time())})
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=settings.session_max_age_days * 86400,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",  # correct behind a proxy with --proxy-headers
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, samesite="lax")


def session_valid(request: Request, settings: Settings) -> bool:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return False
    try:
        data = _serializer(settings).loads(token, max_age=settings.session_max_age_days * 86400)
    except BadSignature:  # also covers SignatureExpired
        return False
    return isinstance(data, dict) and data.get("v") == 1


def require_session(request: Request) -> None:
    """Dependency attached to every protected /api router."""
    if not session_valid(request, get_settings()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")


def client_ip(request: Request) -> str:
    # uvicorn --proxy-headers rewrites request.client from X-Forwarded-For for trusted proxies.
    return (request.client.host if request.client else "unknown")[:64]


def recent_failures(db: Session, ip: str) -> int:
    since = utcnow() - FAILED_WINDOW
    stmt = select(func.count()).where(
        LoginAttempt.ip == ip,
        LoginAttempt.success.is_(False),
        LoginAttempt.attempted_at >= since,
    )
    return db.scalar(stmt) or 0


def record_attempt(db: Session, ip: str, success: bool) -> None:
    db.add(LoginAttempt(ip=ip, success=success, attempted_at=utcnow()))
    db.commit()
