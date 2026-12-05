from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import protected_router, provider_router
from app.db import get_db
from app.models import WatchlistEntry
from app.models.enums import Source
from app.providers.mock import UNIVERSE
from app.providers.router import ProviderRouter
from app.schemas.quote import QuoteOut
from app.schemas.watchlist import StockOut, WatchlistAddIn, WatchlistRowOut
from app.services import watchlist as svc
from app.services.symbols import InvalidSymbol, classify

router = protected_router(tags=["watchlist"])


def _row(entry: WatchlistEntry, quote) -> WatchlistRowOut:
    return WatchlistRowOut(
        id=entry.id,
        position=entry.position,
        added_at=entry.added_at,
        stock=StockOut.model_validate(entry.stock),
        quote=QuoteOut.from_quote(quote) if quote else None,
    )


@router.get("/watchlist", response_model=list[WatchlistRowOut])
def get_watchlist(
    db: Session = Depends(get_db), providers: ProviderRouter = Depends(provider_router)
):
    entries = svc.list_watchlist(db)
    quotes = providers.get_quotes([e.stock.symbol for e in entries])
    return [_row(e, quotes.get(e.stock.symbol)) for e in entries]


@router.post("/watchlist", response_model=WatchlistRowOut, status_code=status.HTTP_201_CREATED)
def add(
    body: WatchlistAddIn,
    db: Session = Depends(get_db),
    providers: ProviderRouter = Depends(provider_router),
):
    try:
        info = classify(body.symbol)
    except InvalidSymbol as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc

    # Validate with a quote fetch first. A sample quote only proves the symbol exists if it is
    # one of Mock's own symbols; otherwise Mock would "validate" any typo.
    quote = providers.get_quote(info.symbol)
    known_sample = quote is not None and quote.source == Source.SAMPLE and info.symbol in UNIVERSE
    if quote is None or (quote.source != Source.LIVE and not known_sample):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            f"Could not validate {info.symbol}: no live quote available",
        )

    name = body.name or (UNIVERSE[info.symbol].name if info.symbol in UNIVERSE else info.symbol)
    stock = svc.get_or_create_stock(db, info, name)
    try:
        entry = svc.add_to_watchlist(db, stock)
    except svc.AlreadyInWatchlist as exc:
        db.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"{info.symbol} is already in the watchlist"
        ) from exc
    db.commit()
    db.refresh(entry)
    return _row(entry, quote)


@router.delete("/watchlist/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove(entry_id: int, db: Session = Depends(get_db)) -> None:
    entry = db.get(WatchlistEntry, entry_id)
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Watchlist entry not found")
    svc.remove_from_watchlist(db, entry)
    db.commit()
