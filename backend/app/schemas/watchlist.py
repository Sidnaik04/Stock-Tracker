from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Market
from app.schemas.quote import QuoteOut


class StockOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    symbol: str
    name: str
    exchange: str
    market: Market
    currency: str


class WatchlistRowOut(BaseModel):
    id: int
    position: int
    added_at: datetime
    stock: StockOut
    quote: QuoteOut | None


class WatchlistAddIn(BaseModel):
    symbol: str = Field(min_length=1, max_length=32)
    name: str | None = Field(default=None, max_length=200)
