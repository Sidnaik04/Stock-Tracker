from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_col, enum_check, updated_at_col
from app.models.enums import ActionType


class CorporateAction(Base):
    """A dividend, bonus issue or split.

    Identity is (stock, type, ex_date, dedupe_key); dedupe_key is the amount quantised to 4 dp
    for dividends, or "new:held" for bonuses/splits.
    """

    __tablename__ = "corporate_actions"
    __table_args__ = (
        enum_check("type", ActionType),
        UniqueConstraint("stock_id", "type", "ex_date", "dedupe_key"),
        Index(None, "ex_date"),
        Index(None, "stock_id", "ex_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(String(10))
    ex_date: Mapped[date] = mapped_column(Date)
    record_date: Mapped[date | None] = mapped_column(Date)
    payment_date: Mapped[date | None] = mapped_column(Date)
    amount: Mapped[Decimal | None]
    currency: Mapped[str | None] = mapped_column(String(3))
    ratio_new: Mapped[int | None] = mapped_column(Integer)
    ratio_held: Mapped[int | None] = mapped_column(Integer)
    multiplier: Mapped[Decimal | None]  # quantity factor, e.g. 2 for a 1:1 bonus
    dedupe_key: Mapped[str] = mapped_column(String(32))
    purpose: Mapped[str | None] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String(24))
    first_seen_at: Mapped[datetime] = created_at_col()
    updated_at: Mapped[datetime] = updated_at_col()
