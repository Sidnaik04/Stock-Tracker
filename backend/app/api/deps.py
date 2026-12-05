from fastapi import APIRouter, Depends

from app.providers.router import ProviderRouter, get_router
from app.security import require_session


def protected_router(**kwargs) -> APIRouter:
    """An /api router whose every route requires a valid session."""
    return APIRouter(prefix="/api", dependencies=[Depends(require_session)], **kwargs)


def provider_router() -> ProviderRouter:
    return get_router()
