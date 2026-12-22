"""Tests for watchlist endpoints."""


class TestGetWatchlist:
    def test_default_watchlist(self, client):
        resp = client.get("/api/watchlist")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["tickers"]) == 10
        tickers = [t["ticker"] for t in data["tickers"]]
        assert "AAPL" in tickers
        assert "GOOGL" in tickers

    def test_watchlist_includes_prices(self, client):
        resp = client.get("/api/watchlist")
        data = resp.json()
        aapl = next(t for t in data["tickers"] if t["ticker"] == "AAPL")
        assert aapl["price"] == 150.0


class TestAddTicker:
    def test_add_new_ticker(self, client, market_source):
        resp = client.post("/api/watchlist", json={"ticker": "PYPL"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert data["ticker"] == "PYPL"
        market_source.add_ticker.assert_called_once_with("PYPL")

    def test_add_lowercased_ticker(self, client, market_source):
        resp = client.post("/api/watchlist", json={"ticker": "pypl"})
        data = resp.json()
        assert data["ticker"] == "PYPL"

    def test_add_duplicate_ticker(self, client, market_source):
        resp = client.post("/api/watchlist", json={"ticker": "AAPL"})
        assert resp.status_code == 200
        market_source.add_ticker.assert_not_called()


class TestRemoveTicker:
    def test_remove_ticker(self, client, market_source):
        resp = client.delete("/api/watchlist/AAPL")
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        market_source.remove_ticker.assert_called_once_with("AAPL")

    def test_remove_nonexistent_ticker(self, client, market_source):
        resp = client.delete("/api/watchlist/UNKNOWN")
        assert resp.status_code == 200
        market_source.remove_ticker.assert_not_called()

    def test_remove_then_get_watchlist(self, client, market_source):
        client.delete("/api/watchlist/AAPL")
        resp = client.get("/api/watchlist")
        tickers = [t["ticker"] for t in resp.json()["tickers"]]
        assert "AAPL" not in tickers
