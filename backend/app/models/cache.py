"""Postgres caches. Only live provider data is stored here; sample (mock) data is never cached."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Rate, enum_check
from app.models.enums import HistoryRange


class QuoteCache(Base):
    __tablename__ = "quote_cache"
    __table_args__ = (Index(None, "fetched_at"),)

    symbol: Mapped[str] = mapped_column(String(32), primary_key=True)
    price: Mapped[Decimal]
    prev_close: Mapped[Decimal | None]
    change: Mapped[Decimal | None]
    change_pct: Mapped[Decimal | None]
    currency: Mapped[str] = mapped_column(String(3))
    provider: Mapped[str] = mapped_column(String(24))
    as_of: Mapped[datetime]
    fetched_at: Mapped[datetime]


class HistoryCache(Base):
    """One row per (symbol, range). Candles are JSON with prices as strings (no floats stored)."""

    __tablename__ = "history_cache"
    __table_args__ = (
        enum_check("range", HistoryRange),
        UniqueConstraint("symbol", "range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32))
    range: Mapped[str] = mapped_column(String(3))
    interval: Mapped[str] = mapped_column(String(4))
    candles: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    provider: Mapped[str] = mapped_column(String(24))
    as_of: Mapped[datetime]
    fetched_at: Mapped[datetime]


class FetchState(Base):
    """When a list-type cache (news, actions, search) was last fetched for a key."""

    __tablename__ = "fetch_state"

    kind: Mapped[str] = mapped_column(String(16), primary_key=True)
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    fetched_at: Mapped[datetime]
    provider: Mapped[str | None] = mapped_column(String(24))
    payload: Mapped[Any | None] = mapped_column(JSONB)
    last_error: Mapped[str | None] = mapped_column(Text)


class FxRate(Base):
    __tablename__ = "fx_rates"

    pair: Mapped[str] = mapped_column(String(6), primary_key=True)
    rate: Mapped[Decimal] = mapped_column(Rate)
    provider: Mapped[str] = mapped_column(String(24))
    as_of: Mapped[datetime]
    fetched_at: Mapped[datetime]
