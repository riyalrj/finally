"""Tests for portfolio endpoints."""

from app.db import repositories as repo


class TestGetPortfolio:
    def test_initial_portfolio(self, client):
        resp = client.get("/api/portfolio")
        assert resp.status_code == 200
        data = resp.json()
        assert data["cash"] == 10000.0
        assert data["total_value"] == 10000.0
        assert data["positions"] == []

    def test_portfolio_with_position(self, client, conn, cache):
        resp = client.post("/api/portfolio/trade", json={
            "ticker": "AAPL", "quantity": 10, "side": "buy"
        })
        assert "error" not in resp.json()

        resp = client.get("/api/portfolio")
        data = resp.json()
        assert data["cash"] == 10000.0 - 10 * 150.0
        assert len(data["positions"]) == 1
        pos = data["positions"][0]
        assert pos["ticker"] == "AAPL"
        assert pos["quantity"] == 10
        assert pos["current_price"] == 150.0
        assert pos["unrealized_pnl"] == 0.0


class TestTrade:
    def test_buy(self, client):
        resp = client.post("/api/portfolio/trade", json={
            "ticker": "AAPL", "quantity": 5, "side": "buy"
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "trade" in data
        assert data["trade"]["ticker"] == "AAPL"
        assert data["trade"]["side"] == "buy"
        assert "portfolio" in data
        assert data["portfolio"]["cash"] == 10000.0 - 5 * 150.0

    def test_sell(self, client):
        client.post("/api/portfolio/trade", json={
            "ticker": "AAPL", "quantity": 10, "side": "buy"
        })
        resp = client.post("/api/portfolio/trade", json={
            "ticker": "AAPL", "quantity": 5, "side": "sell"
        })
        data = resp.json()
        assert "trade" in data
        assert data["trade"]["side"] == "sell"

    def test_buy_insufficient_cash(self, client):
        resp = client.post("/api/portfolio/trade", json={
            "ticker": "AAPL", "quantity": 10000, "side": "buy"
        })
        data = resp.json()
        assert "error" in data
        assert "Insufficient cash" in data["error"]

    def test_sell_no_position(self, client):
        resp = client.post("/api/portfolio/trade", json={
            "ticker": "AAPL", "quantity": 5, "side": "sell"
        })
        data = resp.json()
        assert "error" in data
        assert "No position" in data["error"]

    def test_trade_records_in_history(self, client, conn):
        client.post("/api/portfolio/trade", json={
            "ticker": "AAPL", "quantity": 5, "side": "buy"
        })
        trades = repo.get_trades(conn)
        assert len(trades) == 1
        assert trades[0]["ticker"] == "AAPL"


class TestPortfolioHistory:
    def test_empty_history(self, client):
        resp = client.get("/api/portfolio/history")
        assert resp.status_code == 200
        data = resp.json()
        assert data["snapshots"] == []

    def test_history_after_trade(self, client):
        client.post("/api/portfolio/trade", json={
            "ticker": "AAPL", "quantity": 5, "side": "buy"
        })
        resp = client.get("/api/portfolio/history")
        data = resp.json()
        assert len(data["snapshots"]) == 1
        assert data["snapshots"][0]["total_value"] > 0
