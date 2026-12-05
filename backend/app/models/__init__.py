"""Import every model so Base.metadata is complete (Alembic autogenerate relies on this)."""

from app.models.alerts import AlertCooldown, AlertLog, AlertRule
from app.models.base import Base
from app.models.cache import FetchState, FxRate, HistoryCache, QuoteCache
from app.models.corporate_action import CorporateAction
from app.models.holdings import HoldingLot
from app.models.news import NewsItem, news_item_stocks
from app.models.stock import Stock, WatchlistEntry
from app.models.system import LoginAttempt, ProviderHealth, Setting, WorkerLock, WorkerRun

__all__ = [
    "AlertCooldown",
    "AlertLog",
    "AlertRule",
    "Base",
    "CorporateAction",
    "FetchState",
    "FxRate",
    "HistoryCache",
    "HoldingLot",
    "LoginAttempt",
    "NewsItem",
    "ProviderHealth",
    "QuoteCache",
    "Setting",
    "Stock",
    "WatchlistEntry",
    "WorkerLock",
    "WorkerRun",
    "news_item_stocks",
]
