from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, created_at_col, enum_check
from app.models.enums import Market


class Stock(Base):
    __tablename__ = "stocks"
    __table_args__ = (enum_check("market", Market),)

    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    exchange: Mapped[str] = mapped_column(String(16))
    market: Mapped[str] = mapped_column(String(2))
    currency: Mapped[str] = mapped_column(String(3))
    created_at: Mapped[datetime] = created_at_col()

    watchlist_entry: Mapped["WatchlistEntry | None"] = relationship(
        back_populates="stock", uselist=False
    )


class WatchlistEntry(Base):
    __tablename__ = "watchlist"
    __table_args__ = (Index(None, "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id", ondelete="CASCADE"), unique=True)
    position: Mapped[int] = mapped_column(Integer)
    added_at: Mapped[datetime] = created_at_col()
    actions_baselined: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    news_baselined: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))

    stock: Mapped[Stock] = relationship(back_populates="watchlist_entry", lazy="joined")
