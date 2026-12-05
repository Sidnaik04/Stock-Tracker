"""Watchlist operations shared by the API and first-launch seeding."""

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import AlertRule, Stock, WatchlistEntry
from app.services.symbols import SymbolInfo


class AlreadyInWatchlist(Exception):
    pass


def get_or_create_stock(
    db: Session, info: SymbolInfo, name: str, exchange: str | None = None
) -> Stock:
    stock = db.scalar(select(Stock).where(Stock.symbol == info.symbol))
    if stock is None:
        stock = Stock(
            symbol=info.symbol,
            name=name[:200],
            exchange=exchange or info.exchange,
            market=info.market.value,
            currency=info.currency,
        )
        db.add(stock)
        db.flush()
    return stock


def add_to_watchlist(db: Session, stock: Stock) -> WatchlistEntry:
    existing = db.scalar(select(WatchlistEntry).where(WatchlistEntry.stock_id == stock.id))
    if existing is not None:
        raise AlreadyInWatchlist(stock.symbol)
    position = (db.scalar(select(func.max(WatchlistEntry.position))) or 0) + 1
    entry = WatchlistEntry(stock_id=stock.id, position=position)
    db.add(entry)
    db.flush()
    return entry


def remove_from_watchlist(db: Session, entry: WatchlistEntry) -> None:
    """Delete the entry and disable (but keep) the stock's alert rule. Lots and the stock row stay."""
    db.execute(update(AlertRule).where(AlertRule.stock_id == entry.stock_id).values(enabled=False))
    db.delete(entry)


def list_watchlist(db: Session) -> list[WatchlistEntry]:
    return list(db.scalars(select(WatchlistEntry).order_by(WatchlistEntry.position)).all())
