from sqlalchemy import delete, select

from app.models import Setting, WatchlistEntry
from app.services.seed import SEED_WATCHLIST, seed_watchlist


def _symbols(db) -> list[str]:
    entries = db.scalars(select(WatchlistEntry).order_by(WatchlistEntry.position)).all()
    return [e.stock.symbol for e in entries]


def test_first_launch_seeds_watchlist_in_order(db):
    assert seed_watchlist(db) is True
    db.commit()
    assert _symbols(db) == [s for s, _ in SEED_WATCHLIST]
    entries = db.scalars(select(WatchlistEntry)).all()
    by_symbol = {e.stock.symbol: e.stock for e in entries}
    assert by_symbol["RELIANCE.NS"].exchange == "NSE"
    assert by_symbol["SBIN.BO"].exchange == "BSE"
    assert by_symbol["SBIN.BO"].currency == "INR"
    assert by_symbol["AAPL"].market == "US"
    assert by_symbol["VOO"].currency == "USD"
    assert all(e.actions_baselined is False for e in entries)  # first actions fetch is silent


def test_seeding_runs_only_once(db):
    assert seed_watchlist(db) is True
    db.commit()
    assert seed_watchlist(db) is False
    db.commit()
    assert len(_symbols(db)) == len(SEED_WATCHLIST)


def test_emptied_watchlist_is_not_reseeded(db):
    seed_watchlist(db)
    db.commit()
    db.execute(delete(WatchlistEntry))
    db.commit()
    assert seed_watchlist(db) is False
    assert _symbols(db) == []


def test_existing_watchlist_is_left_alone(db):
    seed_watchlist(db)
    db.commit()
    db.execute(delete(Setting).where(Setting.key == "seeded"))  # e.g. restored database
    db.execute(delete(WatchlistEntry).where(WatchlistEntry.position > 2))
    db.commit()
    assert seed_watchlist(db) is False
    db.commit()
    assert _symbols(db) == ["RELIANCE.NS", "TCS.NS"]
    assert db.get(Setting, "seeded") is not None


def test_app_startup_seeds(auth_client):
    rows = auth_client.get("/api/watchlist").json()
    assert [r["stock"]["symbol"] for r in rows] == [s for s, _ in SEED_WATCHLIST]
