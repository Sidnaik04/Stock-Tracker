from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at_col, enum_check, updated_at_col
from app.models.enums import AlertStatus, AlertType, NtfyStatus


class AlertRule(Base):
    __tablename__ = "alert_rules"
    __table_args__ = (
        CheckConstraint(
            "high_target IS NULL OR low_target IS NULL OR high_target > low_target",
            name="high_above_low",
        ),
        CheckConstraint("high_target IS NULL OR high_target > 0", name="high_positive"),
        CheckConstraint("low_target IS NULL OR low_target > 0", name="low_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    stock_id: Mapped[int] = mapped_column(ForeignKey("stocks.id", ondelete="CASCADE"), unique=True)
    high_target: Mapped[Decimal | None]
    low_target: Mapped[Decimal | None]
    enabled: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    updated_at: Mapped[datetime] = updated_at_col()


class AlertCooldown(Base):
    """Last time an alert of `type` was sent for a stock. Simulated alerts keep their own cooldown."""

    __tablename__ = "alert_cooldowns"
    __table_args__ = (enum_check("type", AlertType),)

    stock_id: Mapped[int] = mapped_column(
        ForeignKey("stocks.id", ondelete="CASCADE"), primary_key=True
    )
    type: Mapped[str] = mapped_column(String(10), primary_key=True)
    simulated: Mapped[bool] = mapped_column(Boolean, primary_key=True)
    last_sent_at: Mapped[datetime]


class AlertLog(Base):
    __tablename__ = "alert_log"
    __table_args__ = (
        enum_check("type", AlertType),
        enum_check("status", AlertStatus),
        enum_check("ntfy_status", NtfyStatus),
        Index("ix_alert_log_created_at_desc", text("created_at DESC")),
        Index(None, "stock_id", "created_at"),
        Index(
            "ix_alert_log_unread",
            "id",
            postgresql_where=text("read_at IS NULL AND status = 'sent'"),
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    stock_id: Mapped[int | None] = mapped_column(ForeignKey("stocks.id", ondelete="CASCADE"))
    corporate_action_id: Mapped[int | None] = mapped_column(
        ForeignKey("corporate_actions.id", ondelete="SET NULL")
    )
    type: Mapped[str] = mapped_column(String(10))
    price: Mapped[Decimal | None]
    target: Mapped[Decimal | None]
    currency: Mapped[str | None] = mapped_column(String(3))
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(12))
    simulated: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    ntfy_status: Mapped[str] = mapped_column(String(16))
    ntfy_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = created_at_col()
    read_at: Mapped[datetime | None]
