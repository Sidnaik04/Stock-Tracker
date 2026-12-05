"""MockProvider and router fallback. No database needed."""

import time
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.models.enums import ActionType, HistoryRange, Market, Source
from app.providers.base import ProviderError, Quote
from app.providers.mock import UNIVERSE, MockProvider
from app.providers.router import Capability, ProviderRouter

T0 = datetime(2026, 3, 10, 6, 2, 30, tzinfo=UTC)


def mock_at(t: datetime) -> MockProvider:
    return MockProvider(clock=lambda: t)


def test_quotes_are_sample_and_deterministic_within_bucket():
    a = mock_at(T0).get_quotes(["RELIANCE.NS", "AAPL"])
    b = mock_at(T0 + timedelta(minutes=2)).get_quotes(["RELIANCE.NS", "AAPL"])  # same 5-min bucket
    assert a == b
    for q in a:
        assert q.source == Source.SAMPLE
        assert q.provider == "mock"
        assert q.as_of == datetime(2026, 3, 10, 6, 0, tzinfo=UTC)
        assert isinstance(q.price, Decimal)
        assert q.change == q.price - q.prev_close
    assert {q.symbol: q.currency for q in a} == {"RELIANCE.NS": "INR", "AAPL": "USD"}


def test_quotes_move_between_buckets():
    prices = {
        mock_at(T0 + timedelta(minutes=5 * i)).get_quotes(["TCS.NS"])[0].price for i in range(12)
    }
    assert len(prices) > 6


def test_prices_stay_near_base_over_a_day():
    base = UNIVERSE["INFY.NS"].base
    for i in range(0, 288, 7):
        q = mock_at(datetime(2026, 3, 10, tzinfo=UTC) + timedelta(minutes=5 * i)).get_quotes(
            ["INFY.NS"]
        )[0]
        assert 0.6 * base < float(q.price) < 1.4 * base


def test_unknown_symbol_still_gets_a_sample_quote():
    (q,) = mock_at(T0).get_quotes(["ZZTOP.NS"])
    assert q.source == Source.SAMPLE
    assert q.currency == "INR"


def test_invalid_symbols_are_skipped():
    assert mock_at(T0).get_quotes(["not a symbol!"]) == []


def test_sample_actions_news_history():
    m = mock_at(T0)
    actions = m.get_actions("HDFCBANK.NS")
    assert {a.type for a in actions} == {ActionType.DIVIDEND, ActionType.BONUS}
    assert any(a.ex_date >= T0.date() for a in actions)  # upcoming
    assert any(a.ex_date < T0.date() for a in actions)  # past
    assert all(a.source == Source.SAMPLE for a in actions)

    news = m.get_news("AAPL", since=T0 - timedelta(days=7))
    assert 3 <= len(news) <= 5
    assert all(n.url.startswith("https://example.com/") for n in news)
    assert all(n.headline.startswith("[Sample]") for n in news)

    hist = m.get_history("MSFT", HistoryRange.M1)
    assert hist.source == Source.SAMPLE and len(hist.candles) > 20
    assert all(c.l <= min(c.o, c.c) and c.h >= max(c.o, c.c) for c in hist.candles)


def test_search_matches_symbol_and_name():
    res = mock_at(T0).search("infos")
    assert [m.symbol for m in res] == ["INFY.NS"]
    assert res[0].market == Market.IN


# -- router fallback ---------------------------------------------------------------------


class Failing:
    name = "failing"
    markets = frozenset({Market.US, Market.IN})

    def get_quotes(self, symbols):
        raise ProviderError("boom")

    def get_news(self, symbol, since):
        raise RuntimeError("unexpected crash")


class Partial:
    """Live provider that only knows AAPL."""

    name = "partial"
    markets = frozenset({Market.US})

    def get_quotes(self, symbols):
        return [
            Quote(s, Decimal("1.00"), None, None, None, "USD", T0, Source.LIVE, self.name)
            for s in symbols
            if s == "AAPL"
        ]


class Slow:
    name = "slow"
    markets = frozenset({Market.US})

    def get_quotes(self, symbols):
        time.sleep(1)
        return []


def test_router_without_live_providers_uses_mock():
    quotes = ProviderRouter(mock=mock_at(T0)).get_quotes(["AAPL", "TCS.NS"])
    assert {q.source for q in quotes.values()} == {Source.SAMPLE}


def test_router_falls_back_to_mock_on_errors():
    health = []
    r = ProviderRouter(
        chains={
            Capability.QUOTES: {Market.US: [Failing()]},
            Capability.NEWS: {Market.US: [Failing()]},
        },
        mock=mock_at(T0),
        on_result=lambda name, cap, err: health.append((name, cap, err is None)),
    )
    q = r.get_quotes(["AAPL"])["AAPL"]
    assert q.source == Source.SAMPLE
    assert r.get_news("AAPL", T0 - timedelta(days=7))  # non-ProviderError crash also falls back
    assert health == [("failing", Capability.QUOTES, False), ("failing", Capability.NEWS, False)]


def test_router_only_falls_back_for_missing_symbols():
    r = ProviderRouter(
        chains={Capability.QUOTES: {Market.US: [Failing(), Partial()]}}, mock=mock_at(T0)
    )
    quotes = r.get_quotes(["AAPL", "MSFT", "aapl"])
    assert quotes["AAPL"].source == Source.LIVE
    assert quotes["MSFT"].source == Source.SAMPLE
    assert len(quotes) == 2


def test_router_times_out_slow_providers():
    r = ProviderRouter(
        chains={Capability.QUOTES: {Market.US: [Slow()]}}, mock=mock_at(T0), timeout=0.2
    )
    started = time.monotonic()
    assert r.get_quotes(["AAPL"])["AAPL"].source == Source.SAMPLE
    assert time.monotonic() - started < 0.9


@pytest.mark.parametrize(
    ("raw", "symbol", "market", "exchange"),
    [
        ("reliance.ns", "RELIANCE.NS", Market.IN, "NSE"),
        ("SBIN.BO", "SBIN.BO", Market.IN, "BSE"),
        ("aapl", "AAPL", Market.US, "US"),
        ("BRK.B", "BRK-B", Market.US, "US"),
        ("M&M.NS", "M&M.NS", Market.IN, "NSE"),
    ],
)
def test_classify(raw, symbol, market, exchange):
    from app.services.symbols import classify

    info = classify(raw)
    assert (info.symbol, info.market, info.exchange) == (symbol, market, exchange)


@pytest.mark.parametrize("raw", ["VOD.L", "", "TOOLONGTICKER", "AB CD"])
def test_classify_rejects_other_markets(raw):
    from app.services.symbols import InvalidSymbol, classify

    with pytest.raises(InvalidSymbol):
        classify(raw)
