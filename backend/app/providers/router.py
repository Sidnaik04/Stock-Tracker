"""ProviderRouter: picks providers per market and capability, falls back in order, ends at Mock.

Never raises for provider problems: any exception, timeout or rate limit is logged as a warning and
the next provider is tried. MockProvider is always the last resort, so callers always get data
(tagged source="sample" when it came from Mock).

Phase 1 wires only MockProvider. Phase 2 adds Finnhub / Yahoo / NSE / paid-Indian providers and
the stale-cache step (US: Finnhub → Yahoo → stale cache → Mock; IN: Paid → Yahoo(+NSE) → stale → Mock).
"""

import logging
from collections.abc import Callable
from datetime import datetime
from enum import StrEnum
from functools import lru_cache
from typing import Any

from app.models.enums import HistoryRange, Market
from app.providers.base import (
    CorporateAction,
    History,
    NewsItem,
    Quote,
    SymbolMatch,
)
from app.providers.mock import MockProvider
from app.providers.timeout import run_with_timeout
from app.services.symbols import InvalidSymbol, classify

log = logging.getLogger(__name__)


class Capability(StrEnum):
    QUOTES = "quotes"
    SEARCH = "search"
    ACTIONS = "actions"
    NEWS = "news"
    HISTORY = "history"


# capability -> market -> ordered providers (Mock is implicit and always last)
Chains = dict[Capability, dict[Market, list[Any]]]
HealthHook = Callable[[str, Capability, Exception | None], None]


class ProviderRouter:
    def __init__(
        self,
        chains: Chains | None = None,
        mock: MockProvider | None = None,
        on_result: HealthHook | None = None,
        timeout: float | None = None,
    ):
        self.chains: Chains = chains or {}
        self.mock = mock or MockProvider()
        self._on_result = on_result
        self._timeout = timeout

    # -- helpers --------------------------------------------------------------------------
    def chain(self, capability: Capability, market: Market) -> list[Any]:
        return list(self.chains.get(capability, {}).get(market, []))

    def active_providers(self) -> list[str]:
        names = {
            p.name for by_market in self.chains.values() for ps in by_market.values() for p in ps
        }
        return sorted(names)

    def _call(self, provider: Any, capability: Capability, fn: Callable[[], Any]) -> Any:
        try:
            result = run_with_timeout(fn, self._timeout) if self._timeout else run_with_timeout(fn)
        except Exception as exc:  # noqa: BLE001 - any provider failure means "try the next one"
            log.warning("provider %s failed for %s: %s", provider.name, capability, exc)
            self._record(provider.name, capability, exc)
            raise
        self._record(provider.name, capability, None)
        return result

    def _record(self, name: str, capability: Capability, error: Exception | None) -> None:
        if self._on_result is None:
            return
        try:
            self._on_result(name, capability, error)
        except Exception:  # noqa: BLE001 - health tracking must never break a request
            log.exception("provider health hook failed")

    def _first_success(self, capability: Capability, market: Market, call: Callable[[Any], Any]):
        for provider in self.chain(capability, market):
            try:
                return self._call(provider, capability, lambda p=provider: call(p))
            except Exception:  # noqa: BLE001
                continue
        return call(self.mock)

    # -- capabilities ---------------------------------------------------------------------
    def get_quotes(self, symbols: list[str]) -> dict[str, Quote]:
        """Quotes keyed by canonical symbol. Invalid symbols are skipped."""
        by_market: dict[Market, list[str]] = {}
        for raw in symbols:
            try:
                info = classify(raw)
            except InvalidSymbol:
                log.info("skipping unsupported symbol %r", raw)
                continue
            by_market.setdefault(info.market, [])
            if info.symbol not in by_market[info.market]:
                by_market[info.market].append(info.symbol)

        out: dict[str, Quote] = {}
        for market, wanted in by_market.items():
            remaining = list(wanted)
            for provider in self.chain(Capability.QUOTES, market):
                if not remaining:
                    break
                try:
                    quotes = self._call(
                        provider,
                        Capability.QUOTES,
                        lambda p=provider, r=tuple(remaining): p.get_quotes(list(r)),
                    )
                except Exception:  # noqa: BLE001
                    continue
                for q in quotes:
                    if q.symbol in remaining:
                        out[q.symbol] = q
                remaining = [s for s in remaining if s not in out]
            if remaining:
                for q in self.mock.get_quotes(remaining):
                    out[q.symbol] = q
        return out

    def get_quote(self, symbol: str) -> Quote | None:
        info = classify(symbol)
        return self.get_quotes([info.symbol]).get(info.symbol)

    def search(self, query: str) -> list[SymbolMatch]:
        """Merge results from every search provider that answers; Mock only if none answers."""
        providers: list[Any] = []
        for market in Market:
            for p in self.chain(Capability.SEARCH, market):
                if p not in providers:
                    providers.append(p)
        answered = False
        results: dict[str, SymbolMatch] = {}
        for p in providers:
            try:
                matches = self._call(p, Capability.SEARCH, lambda p=p: p.search(query))
            except Exception:  # noqa: BLE001
                continue
            answered = True
            for m in matches:
                results.setdefault(m.symbol, m)
        if not answered:
            return self.mock.search(query)
        return list(results.values())

    def get_history(self, symbol: str, range: HistoryRange) -> History:
        info = classify(symbol)
        return self._first_success(
            Capability.HISTORY, info.market, lambda p: p.get_history(info.symbol, range)
        )

    def get_actions(self, symbol: str) -> list[CorporateAction]:
        info = classify(symbol)
        return self._first_success(
            Capability.ACTIONS, info.market, lambda p: p.get_actions(info.symbol)
        )

    def get_news(self, symbol: str, since: datetime) -> list[NewsItem]:
        info = classify(symbol)
        return self._first_success(
            Capability.NEWS, info.market, lambda p: p.get_news(info.symbol, since)
        )


def build_router() -> ProviderRouter:
    """Phase 1: Mock only. Live providers are registered here in Phase 2."""
    return ProviderRouter(chains={})


@lru_cache
def get_router() -> ProviderRouter:
    return build_router()
