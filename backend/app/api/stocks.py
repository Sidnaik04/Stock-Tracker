from fastapi import Depends, HTTPException, Query, status

from app.api.deps import protected_router, provider_router
from app.providers.router import ProviderRouter
from app.schemas.quote import QuoteOut
from app.services.symbols import InvalidSymbol, classify

router = protected_router(tags=["stocks"])


@router.get("/stocks/{symbol}/quote", response_model=QuoteOut)
def get_quote(symbol: str, providers: ProviderRouter = Depends(provider_router)):
    try:
        info = classify(symbol)
    except InvalidSymbol as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    quote = providers.get_quote(info.symbol)
    if quote is None:  # cannot happen while Mock is the last resort, but never 500
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "No quote available")
    return QuoteOut.from_quote(quote)


@router.get("/quotes", response_model=list[QuoteOut])
def get_quotes(
    symbols: str = Query(..., description="Comma-separated symbols", max_length=1000),
    providers: ProviderRouter = Depends(provider_router),
):
    wanted = [s for s in (x.strip() for x in symbols.split(",")) if s][:50]
    quotes = providers.get_quotes(wanted)
    return [QuoteOut.from_quote(q) for q in quotes.values()]
