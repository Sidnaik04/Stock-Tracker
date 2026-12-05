"""Symbol classification. Canonical symbols use Yahoo form: RELIANCE.NS, SBIN.BO, AAPL, BRK-B."""

import re
from dataclasses import dataclass

from app.models.enums import Market

# US tickers: 1-6 chars, optional share class A-C (BRK-B). Other one-letter suffixes are
# foreign exchanges on Yahoo (.L London, .F Frankfurt, .T Tokyo, .V TSX-V) and are rejected.
_US_RE = re.compile(r"^[A-Z][A-Z0-9]{0,5}(-[A-C])?$")
_IN_RE = re.compile(r"^[A-Z0-9&-]{1,20}\.(NS|BO)$")


class InvalidSymbol(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class SymbolInfo:
    symbol: str
    market: Market
    exchange: str  # NSE | BSE | US (refined by providers later)
    currency: str


def normalize(symbol: str) -> str:
    s = symbol.strip().upper()
    # Class shares: accept BRK.B, store BRK-B (Yahoo form). Indian suffixes keep their dot.
    if not s.endswith((".NS", ".BO")):
        s = s.replace(".", "-")
    return s


def classify(symbol: str) -> SymbolInfo:
    """Market, exchange and currency for a symbol. Only NSE, BSE and US listings are supported."""
    s = normalize(symbol)
    if _IN_RE.match(s):
        exchange = "NSE" if s.endswith(".NS") else "BSE"
        return SymbolInfo(s, Market.IN, exchange, "INR")
    if _US_RE.match(s):
        return SymbolInfo(s, Market.US, "US", "USD")
    raise InvalidSymbol(f"Unsupported symbol {symbol!r}: use NSE (.NS), BSE (.BO) or a US ticker")
