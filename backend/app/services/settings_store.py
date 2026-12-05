"""Typed access to the key/value `settings` table."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Setting
from app.models.base import utcnow

DEFAULTS: dict[str, Any] = {
    "cooldown_hours": 3,
}


def get_setting(db: Session, key: str, default: Any = None) -> Any:
    value = db.scalar(select(Setting.value).where(Setting.key == key))
    if value is None:
        return DEFAULTS.get(key, default)
    return value


def set_setting(db: Session, key: str, value: Any) -> None:
    stmt = insert(Setting).values(key=key, value=value, updated_at=utcnow())
    stmt = stmt.on_conflict_do_update(
        index_elements=[Setting.key], set_={"value": value, "updated_at": utcnow()}
    )
    db.execute(stmt)


def claim_setting(db: Session, key: str, value: Any) -> bool:
    """Insert `key` only if it does not exist. True if this call created it (atomic claim)."""
    stmt = (
        insert(Setting)
        .values(key=key, value=value, updated_at=utcnow())
        .on_conflict_do_nothing(index_elements=[Setting.key])
        .returning(Setting.key)
    )
    return db.execute(stmt).scalar() is not None
