"""Provider interfaces. Every piece of external market data enters the app through these.

Records are immutable dataclasses with Decimal money fields and UTC timestamps, and each carries
`source` ("live" | "cached" | "sample") and `provider` so the UI can show where data came from.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol, runtime_checkable

from app.models.enums import ActionType, HistoryRange, Market, Source


class ProviderError(Exception):
    """A provider could not serve the request. The router logs it and tries the next provider."""


class ProviderRateLimited(ProviderError):
    pass


class ProviderTimeout(ProviderError):
    pass


@dataclass(frozen=True, slots=True)
class Quote:
    symbol: str
    price: Decimal
    prev_close: Decimal | None
    change: Decimal | None
    change_pct: Decimal | None
    currency: str
    as_of: datetime
    source: Source
    provider: str


@dataclass(frozen=True, slots=True)
class SymbolMatch:
    symbol: str
    name: str
    exchange: str  # NSE | BSE | US exchange code
    market: Market
    currency: str
    source: Source
    provider: str


@dataclass(frozen=True, slots=True)
class CorporateAction:
    symbol: str
    type: ActionType
    ex_date: date
    source: Source
    provider: str
    record_date: date | None = None
    payment_date: date | None = None
    amount: Decimal | None = None  # dividend per share
    currency: str | None = None
    ratio_new: int | None = None  # bonus a:b → a new shares for every b held
    ratio_held: int | None = None
    purpose: str | None = None


@dataclass(frozen=True, slots=True)
class NewsItem:
    symbol: str
    headline: str
    url: str
    source_name: str
    published_at: datetime
    source: Source
    provider: str
    summary: str | None = None
    is_announcement: bool = False


@dataclass(frozen=True, slots=True)
class Candle:
    t: datetime
    o: Decimal
    h: Decimal
    l: Decimal  # noqa: E741
    c: Decimal
    v: int | None = None


@dataclass(frozen=True, slots=True)
class History:
    symbol: str
    range: HistoryRange
    interval: str
    candles: list[Candle]
    currency: str
    as_of: datetime
    source: Source
    provider: str
    extra: dict = field(default_factory=dict)


@runtime_checkable
class Provider(Protocol):
    name: str
    markets: frozenset[Market]


@runtime_checkable
class QuoteProvider(Provider, Protocol):
    def get_quotes(self, symbols: list[str]) -> list[Quote]:
        """Return quotes for as many of `symbols` as possible (missing ones are simply absent)."""
        ...


@runtime_checkable
class SearchProvider(Provider, Protocol):
    def search(self, query: str) -> list[SymbolMatch]: ...


@runtime_checkable
class CorporateActionProvider(Provider, Protocol):
    def get_actions(self, symbol: str) -> list[CorporateAction]: ...


@runtime_checkable
class NewsProvider(Provider, Protocol):
    def get_news(self, symbol: str, since: datetime) -> list[NewsItem]: ...


@runtime_checkable
class HistoryProvider(Provider, Protocol):
    def get_history(self, symbol: str, range: HistoryRange) -> History: ...
