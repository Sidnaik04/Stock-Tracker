"""MockProvider: deterministic sample data, always tagged source="sample".

Prices follow a random walk seeded by symbol + UTC day; the walk advances one step per 5-minute
bucket, so prices move during the day (and alerts can fire in dev) but are reproducible for any
given time. Symbols outside the fixed universe get a walk around a base derived from the symbol
hash, so the UI is never blank; their sample status is always visible through the source badge.
"""

import hashlib
import random
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache

from app.models.enums import ActionType, HistoryRange, Market, Source
from app.providers.base import (
    Candle,
    CorporateAction,
    History,
    NewsItem,
    Quote,
    SymbolMatch,
)
from app.services.symbols import InvalidSymbol, classify, normalize

BUCKET_SECONDS = 300
BUCKETS_PER_DAY = 86400 // BUCKET_SECONDS
STEP = 0.0025  # max move per 5-min step (±0.25 %)
CENT = Decimal("0.01")


@dataclass(frozen=True, slots=True)
class MockSymbol:
    symbol: str
    name: str
    exchange: str
    market: Market
    currency: str
    base: float
    dividend: Decimal | None


def _m(symbol: str, name: str, base: float, dividend: str | None) -> MockSymbol:
    info = classify(symbol)
    exchange = info.exchange if info.market == Market.IN else "US"
    return MockSymbol(
        symbol,
        name,
        exchange,
        info.market,
        info.currency,
        base,
        Decimal(dividend) if dividend else None,
    )


UNIVERSE: dict[str, MockSymbol] = {
    m.symbol: m
    for m in [
        _m("RELIANCE.NS", "Reliance Industries", 1400.0, "5.50"),
        _m("TCS.NS", "Tata Consultancy Services", 3400.0, "30.00"),
        _m("INFY.NS", "Infosys", 1500.0, "21.00"),
        _m("HDFCBANK.NS", "HDFC Bank", 950.0, "11.00"),
        _m("ITC.NS", "ITC", 410.0, "7.85"),
        _m("SBIN.BO", "State Bank of India", 800.0, "13.70"),
        _m("AAPL", "Apple Inc.", 230.0, "0.26"),
        _m("MSFT", "Microsoft Corporation", 420.0, "0.83"),
        _m("NVDA", "NVIDIA Corporation", 170.0, "0.01"),
        _m("VOO", "Vanguard S&P 500 ETF", 550.0, "1.74"),
    ]
}
BONUS_SYMBOL = "HDFCBANK.NS"  # the one sample bonus issue (1:1)


def _unit(*parts: object) -> float:
    """Deterministic float in [0, 1) from the given parts."""
    digest = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return int.from_bytes(digest[:8], "big") / 2**64


def _money(x: float) -> Decimal:
    return Decimal(str(x)).quantize(CENT, rounding=ROUND_HALF_UP)


def _base(symbol: str) -> float:
    m = UNIVERSE.get(symbol)
    if m:
        return m.base
    return 50 + _unit(symbol, "base") * 1950  # 50..2000


@lru_cache(maxsize=4096)
def _day_walk(symbol: str, day: int) -> tuple[float, ...]:
    """Cumulative relative move at the end of each 5-min bucket of a UTC day."""
    rng = random.Random(f"{symbol}|{day}")
    w, out = 0.0, []
    for _ in range(BUCKETS_PER_DAY):
        w += rng.uniform(-STEP, STEP)
        out.append(w)
    return tuple(out)


def _close(symbol: str, day: int) -> float:
    """Closing price of a UTC day: mean-reverting around the base (±8 %)."""
    return _base(symbol) * (1 + 0.16 * (_unit(symbol, "close", day) - 0.5))


def _price_at(symbol: str, t: datetime) -> float:
    t = t.astimezone(UTC)
    day = t.date().toordinal()
    bucket = (t.hour * 3600 + t.minute * 60 + t.second) // BUCKET_SECONDS
    return _close(symbol, day - 1) * (1 + _day_walk(symbol, day)[bucket])


def _bucket_start(t: datetime) -> datetime:
    ts = int(t.timestamp()) // BUCKET_SECONDS * BUCKET_SECONDS
    return datetime.fromtimestamp(ts, UTC)


class MockProvider:
    name = "mock"
    markets = frozenset({Market.IN, Market.US})

    def __init__(self, clock=lambda: datetime.now(UTC)):
        self._clock = clock

    @staticmethod
    def knows(symbol: str) -> bool:
        return normalize(symbol) in UNIVERSE

    # -- quotes ---------------------------------------------------------------------------
    def get_quotes(self, symbols: list[str]) -> list[Quote]:
        now = self._clock()
        as_of = _bucket_start(now)
        out = []
        for raw in symbols:
            try:
                info = classify(raw)
            except InvalidSymbol:
                continue
            s = info.symbol
            price = _money(_price_at(s, now))
            prev = _money(_close(s, now.date().toordinal() - 1))
            change = price - prev
            pct = (change / prev * 100).quantize(CENT, rounding=ROUND_HALF_UP)
            out.append(
                Quote(s, price, prev, change, pct, info.currency, as_of, Source.SAMPLE, self.name)
            )
        return out

    # -- search ---------------------------------------------------------------------------
    def search(self, query: str) -> list[SymbolMatch]:
        q = query.strip().lower()
        if not q:
            return []
        return [
            SymbolMatch(
                m.symbol, m.name, m.exchange, m.market, m.currency, Source.SAMPLE, self.name
            )
            for m in UNIVERSE.values()
            if q in m.symbol.lower() or q in m.name.lower()
        ]

    # -- history --------------------------------------------------------------------------
    def get_history(self, symbol: str, range: HistoryRange) -> History:
        info = classify(symbol)
        s = info.symbol
        now = self._clock()
        if range in (HistoryRange.D1, HistoryRange.D5):
            minutes = 5 if range == HistoryRange.D1 else 15
            span = timedelta(hours=24) if range == HistoryRange.D1 else timedelta(days=5)
            candles = self._intraday(s, _bucket_start(now) - span, now, timedelta(minutes=minutes))
            interval = f"{minutes}m"
        else:
            days, step, interval = {
                HistoryRange.M1: (31, 1, "1d"),
                HistoryRange.M6: (183, 1, "1d"),
                HistoryRange.Y1: (366, 1, "1d"),
                HistoryRange.Y5: (5 * 366, 7, "1wk"),
            }[range]
            candles = self._daily(s, now.date(), days, step)
        return History(s, range, interval, candles, info.currency, now, Source.SAMPLE, self.name)

    def _intraday(
        self, symbol: str, start: datetime, end: datetime, step: timedelta
    ) -> list[Candle]:
        candles, t = [], start
        while t + step <= end:
            o, c = _price_at(symbol, t), _price_at(symbol, t + step - timedelta(seconds=1))
            wiggle = abs(o - c) * 0.3 + o * 0.0005
            candles.append(
                Candle(
                    t, _money(o), _money(max(o, c) + wiggle), _money(min(o, c) - wiggle), _money(c)
                )
            )
            t += step
        return candles

    def _daily(self, symbol: str, today: date, days: int, step: int) -> list[Candle]:
        candles = []
        for back in range(days, 0, -step):
            d = (today - timedelta(days=back)).toordinal()
            o, c = _close(symbol, d - step), _close(symbol, d)
            wiggle = abs(o - c) * 0.4 + o * 0.004 * _unit(symbol, "wiggle", d)
            t = datetime.combine(date.fromordinal(d), time(0), UTC)
            candles.append(
                Candle(
                    t, _money(o), _money(max(o, c) + wiggle), _money(min(o, c) - wiggle), _money(c)
                )
            )
        return candles

    # -- corporate actions ----------------------------------------------------------------
    def get_actions(self, symbol: str) -> list[CorporateAction]:
        s = normalize(symbol)
        m = UNIVERSE.get(s)
        if m is None or m.dividend is None:
            return []
        today = self._clock().date()
        past = today - timedelta(days=30 + int(_unit(s, "past") * 50))
        upcoming = today + timedelta(days=5 + int(_unit(s, "next") * 20))
        actions = [
            CorporateAction(
                s,
                ActionType.DIVIDEND,
                ex,
                Source.SAMPLE,
                self.name,
                record_date=ex,
                payment_date=ex + timedelta(days=21),
                amount=m.dividend,
                currency=m.currency,
                purpose=f"Sample dividend - {m.currency} {m.dividend} per share",
            )
            for ex in (past, upcoming)
        ]
        if s == BONUS_SYMBOL:
            ex = today + timedelta(days=20)
            actions.append(
                CorporateAction(
                    s,
                    ActionType.BONUS,
                    ex,
                    Source.SAMPLE,
                    self.name,
                    record_date=ex,
                    ratio_new=1,
                    ratio_held=1,
                    purpose="Sample bonus 1:1",
                )
            )
        return actions

    # -- news -----------------------------------------------------------------------------
    def get_news(self, symbol: str, since: datetime) -> list[NewsItem]:
        s = normalize(symbol)
        m = UNIVERSE.get(s)
        if m is None:
            return []
        now = self._clock()
        topics = [
            "quarterly results preview",
            "analyst coverage roundup",
            "management commentary",
            "sector outlook",
            "board meeting notice",
        ]
        count = 3 + int(_unit(s, "news-count") * 3)  # 3..5
        items = []
        for i, topic in enumerate(topics[:count]):
            published = now - timedelta(hours=3 + i * 19 + int(_unit(s, "news", i) * 6))
            if published < since:
                continue
            items.append(
                NewsItem(
                    s,
                    f"[Sample] {m.name}: {topic}",
                    f"https://example.com/sample-news/{s.lower()}/{i}",
                    "Sample News",
                    published,
                    Source.SAMPLE,
                    self.name,
                    summary="Sample item generated for development. Not real news.",
                    is_announcement=(topic == "board meeting notice" and m.market == Market.IN),
                )
            )
        return items
