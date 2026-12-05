from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.models.enums import Source
from app.providers.base import Quote


class QuoteOut(BaseModel):
    """Decimals are serialised as JSON strings to keep exact values."""

    symbol: str
    price: Decimal
    prev_close: Decimal | None
    change: Decimal | None
    change_pct: Decimal | None
    currency: str
    as_of: datetime
    source: Source
    provider: str

    @classmethod
    def from_quote(cls, q: Quote) -> "QuoteOut":
        return cls(
            symbol=q.symbol,
            price=q.price,
            prev_close=q.prev_close,
            change=q.change,
            change_pct=q.change_pct,
            currency=q.currency,
            as_of=q.as_of,
            source=q.source,
            provider=q.provider,
        )
