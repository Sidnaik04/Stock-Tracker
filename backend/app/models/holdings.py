from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_col, updated_at_col


class HoldingLot(Base):
    """One buy lot. Stored as entered; bonus/split adjustments are computed, never written back."""

    __tablename__ = "holding_lots"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("buy_price >= 0", name="buy_price_non_negative"),
        CheckConstraint("fees >= 0", name="fees_non_negative"),
        Index(None, "stock_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id", ondelete="RESTRICT"))
    quantity: Mapped[Decimal]
    buy_price: Mapped[Decimal]
    buy_date: Mapped[date] = mapped_column(Date)
    fees: Mapped[Decimal] = mapped_column(server_default=text("0"))
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_col()
    updated_at: Mapped[datetime] = updated_at_col()
