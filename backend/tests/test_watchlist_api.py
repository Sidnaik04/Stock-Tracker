from decimal import Decimal

from sqlalchemy import select

from app.models import AlertRule, Stock


def test_watchlist_rows_carry_quote_source_and_as_of(auth_client):
    rows = auth_client.get("/api/watchlist").json()
    assert len(rows) == 10
    row = rows[0]
    assert row["stock"] == {
        "id": row["stock"]["id"],
        "symbol": "RELIANCE.NS",
        "name": "Reliance Industries",
        "exchange": "NSE",
        "market": "IN",
        "currency": "INR",
    }
    q = row["quote"]
    assert q["source"] == "sample"
    assert q["as_of"].endswith("Z") or q["as_of"].endswith("+00:00")
    assert isinstance(q["price"], str)  # Decimal serialised as string
    assert Decimal(q["price"]) > 0


def test_quote_endpoint(auth_client):
    q = auth_client.get("/api/stocks/aapl/quote").json()
    assert q["symbol"] == "AAPL"
    assert q["currency"] == "USD"
    assert q["source"] == "sample"
    assert {"price", "prev_close", "change", "change_pct", "as_of", "provider"} <= q.keys()


def test_quote_endpoint_rejects_unsupported_symbol(auth_client):
    assert auth_client.get("/api/stocks/VOD.L/quote").status_code == 422


def test_bulk_quotes(auth_client):
    quotes = auth_client.get("/api/quotes", params={"symbols": "AAPL, TCS.NS,bad sym"}).json()
    assert sorted(q["symbol"] for q in quotes) == ["AAPL", "TCS.NS"]


def test_remove_then_re_add(auth_client, db):
    rows = auth_client.get("/api/watchlist").json()
    nvda = next(r for r in rows if r["stock"]["symbol"] == "NVDA")
    stock_id = nvda["stock"]["id"]
    db.add(AlertRule(stock_id=stock_id, high_target=Decimal("200"), enabled=True))
    db.commit()

    assert auth_client.delete(f"/api/watchlist/{nvda['id']}").status_code == 204
    symbols = [r["stock"]["symbol"] for r in auth_client.get("/api/watchlist").json()]
    assert "NVDA" not in symbols
    db.expire_all()
    rule = db.scalar(select(AlertRule).where(AlertRule.stock_id == stock_id))
    assert rule is not None and rule.enabled is False  # kept, but disabled
    assert db.get(Stock, stock_id) is not None  # stock row kept

    r = auth_client.post("/api/watchlist", json={"symbol": "nvda"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["stock"]["id"] == stock_id
    assert body["position"] == 11  # appended at the end
    assert body["quote"]["source"] == "sample"


def test_add_duplicate_is_conflict(auth_client):
    assert auth_client.post("/api/watchlist", json={"symbol": "AAPL"}).status_code == 409


def test_add_unvalidated_symbol_is_rejected(auth_client):
    # Only Mock is available, and Mock doesn't know this ticker: it cannot be validated.
    r = auth_client.post("/api/watchlist", json={"symbol": "ZZTOP"})
    assert r.status_code == 422
    assert "validate" in r.json()["detail"]


def test_add_unsupported_market_is_rejected(auth_client):
    assert auth_client.post("/api/watchlist", json={"symbol": "VOD.L"}).status_code == 422


def test_remove_unknown_entry_is_404(auth_client):
    assert auth_client.delete("/api/watchlist/99999").status_code == 404
