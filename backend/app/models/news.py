from datetime import datetime

from sqlalchemy import Boolean, Column, ForeignKey, Index, String, Table, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

news_item_stocks = Table(
    "news_item_stocks",
    Base.metadata,
    Column("news_item_id", ForeignKey("news_items.id", ondelete="CASCADE"), primary_key=True),
    Column("stock_id", ForeignKey("stocks.id", ondelete="CASCADE"), primary_key=True, index=True),
)


class NewsItem(Base):
    __tablename__ = "news_items"
    __table_args__ = (
        Index(None, "headline_hash"),
        Index("ix_news_items_published_at_desc", text("published_at DESC")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(Text)
    url_hash: Mapped[str] = mapped_column(String(64), unique=True)
    headline: Mapped[str] = mapped_column(Text)
    headline_hash: Mapped[str] = mapped_column(String(64))
    summary: Mapped[str | None] = mapped_column(Text)
    source_name: Mapped[str] = mapped_column(String(120))
    published_at: Mapped[datetime]
    is_announcement: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    provider: Mapped[str] = mapped_column(String(24))
    fetched_at: Mapped[datetime]
