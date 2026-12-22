"""Tests for trade execution service."""

import sqlite3

import pytest

from app.db.schema import init_db
from app.db import repositories as repo
from app.market.cache import PriceCache
from app.services.trade import execute_trade


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    init_db(c)
    return c


@pytest.fixture
def cache():
    pc = PriceCache()
    pc.update("AAPL", 150.0)
    pc.update("GOOGL", 175.0)
    pc.update("TSLA", 200.0)
    return pc


class TestBuyTrade:
    def test_buy_basic(self, conn, cache):
        trade = execute_trade(conn, cache, "default", "AAPL", "buy", 10)
        assert trade["ticker"] == "AAPL"
        assert trade["side"] == "buy"
        assert trade["quantity"] == 10
        assert trade["price"] == 150.0

        user = repo.get_user(conn)
        assert user["cash_balance"] == pytest.approx(10000 - 1500)

        pos = repo.get_position(conn, "default", "AAPL")
        assert pos["quantity"] == 10
        assert pos["avg_cost"] == 150.0

    def test_buy_updates_avg_cost(self, conn, cache):
        execute_trade(conn, cache, "default", "AAPL", "buy", 10)
        cache.update("AAPL", 160.0)
        execute_trade(conn, cache, "default", "AAPL", "buy", 10)

        pos = repo.get_position(conn, "default", "AAPL")
        assert pos["quantity"] == 20
        assert pos["avg_cost"] == pytest.approx(155.0)

    def test_buy_insufficient_cash(self, conn, cache):
        with pytest.raises(ValueError, match="Insufficient cash"):
            execute_trade(conn, cache, "default", "AAPL", "buy", 1000)

    def test_buy_records_snapshot(self, conn, cache):
        execute_trade(conn, cache, "default", "AAPL", "buy", 10)
        snapshots = repo.get_snapshots(conn)
        assert len(snapshots) == 1


class TestSellTrade:
    def test_sell_basic(self, conn, cache):
        execute_trade(conn, cache, "default", "AAPL", "buy", 10)
        trade = execute_trade(conn, cache, "default", "AAPL", "sell", 5)
        assert trade["side"] == "sell"
        assert trade["quantity"] == 5

        pos = repo.get_position(conn, "default", "AAPL")
        assert pos["quantity"] == 5

    def test_sell_all_shares_deletes_position(self, conn, cache):
        execute_trade(conn, cache, "default", "AAPL", "buy", 10)
        execute_trade(conn, cache, "default", "AAPL", "sell", 10)

        pos = repo.get_position(conn, "default", "AAPL")
        assert pos is None

    def test_sell_no_position(self, conn, cache):
        with pytest.raises(ValueError, match="No position"):
            execute_trade(conn, cache, "default", "AAPL", "sell", 5)

    def test_sell_insufficient_shares(self, conn, cache):
        execute_trade(conn, cache, "default", "AAPL", "buy", 5)
        with pytest.raises(ValueError, match="Insufficient shares"):
            execute_trade(conn, cache, "default", "AAPL", "sell", 10)

    def test_sell_adds_cash(self, conn, cache):
        execute_trade(conn, cache, "default", "AAPL", "buy", 10)
        cash_after_buy = repo.get_user(conn)["cash_balance"]
        execute_trade(conn, cache, "default", "AAPL", "sell", 5)
        cash_after_sell = repo.get_user(conn)["cash_balance"]
        assert cash_after_sell == pytest.approx(cash_after_buy + 750.0)


class TestTradeValidation:
    def test_invalid_side(self, conn, cache):
        with pytest.raises(ValueError, match="Invalid side"):
            execute_trade(conn, cache, "default", "AAPL", "hold", 5)

    def test_zero_quantity(self, conn, cache):
        with pytest.raises(ValueError, match="positive"):
            execute_trade(conn, cache, "default", "AAPL", "buy", 0)

    def test_negative_quantity(self, conn, cache):
        with pytest.raises(ValueError, match="positive"):
            execute_trade(conn, cache, "default", "AAPL", "buy", -5)

    def test_no_price_available(self, conn, cache):
        with pytest.raises(ValueError, match="No price"):
            execute_trade(conn, cache, "default", "UNKNOWN", "buy", 5)

    def test_ticker_uppercased(self, conn, cache):
        trade = execute_trade(conn, cache, "default", "aapl", "buy", 1)
        assert trade["ticker"] == "AAPL"
