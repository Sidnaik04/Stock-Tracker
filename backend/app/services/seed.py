"""First-launch seeding of the watchlist (SPEC 2.2).

Runs only once per database: the `seeded` setting is claimed atomically, so several web workers
starting together seed exactly once, and deleting every symbol later never reseeds.
"""

import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import WatchlistEntry
from app.services.settings_store import claim_setting
from app.services.symbols import classify
from app.services.watchlist import add_to_watchlist, get_or_create_stock

log = logging.getLogger(__name__)

SEED_WATCHLIST: list[tuple[str, str]] = [
    ("RELIANCE.NS", "Reliance Industries"),
    ("TCS.NS", "Tata Consultancy Services"),
    ("INFY.NS", "Infosys"),
    ("HDFCBANK.NS", "HDFC Bank"),
    ("ITC.NS", "ITC"),
    ("SBIN.BO", "State Bank of India"),
    ("AAPL", "Apple Inc."),
    ("MSFT", "Microsoft Corporation"),
    ("NVDA", "NVIDIA Corporation"),
    ("VOO", "Vanguard S&P 500 ETF"),
]


def seed_watchlist(db: Session) -> bool:
    """Seed if never seeded before and the watchlist is empty. Returns True if it seeded.

    The caller commits. Corporate-action/news baselines for these symbols run later (Phase 4);
    `actions_baselined=false` makes their first fetch silent.
    """
    if not claim_setting(db, "seeded", True):
        return False
    if (db.scalar(select(func.count()).select_from(WatchlistEntry)) or 0) > 0:
        return False  # data already present (e.g. restored DB); just mark as seeded
    for symbol, name in SEED_WATCHLIST:
        stock = get_or_create_stock(db, classify(symbol), name)
        add_to_watchlist(db, stock)
    log.info("seeded watchlist with %d symbols", len(SEED_WATCHLIST))
    return True
