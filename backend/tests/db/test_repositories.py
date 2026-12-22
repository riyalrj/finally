"""Tests for database CRUD repositories."""

import sqlite3

from app.db import init_db
from app.db import repositories as repo


def _fresh_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    init_db(conn)
    return conn


class TestUserRepo:
    def test_get_default_user(self):
        conn = _fresh_db()
        user = repo.get_user(conn)
        assert user is not None
        assert user["id"] == "default"
        assert user["cash_balance"] == 10000.0

    def test_get_nonexistent_user(self):
        conn = _fresh_db()
        user = repo.get_user(conn, user_id="nobody")
        assert user is None

    def test_update_cash(self):
        conn = _fresh_db()
        repo.update_cash(conn, "default", 5000.0)
        user = repo.get_user(conn)
        assert user["cash_balance"] == 5000.0

    def test_update_cash_to_zero(self):
        conn = _fresh_db()
        repo.update_cash(conn, "default", 0.0)
        user = repo.get_user(conn)
        assert user["cash_balance"] == 0.0


class TestWatchlistRepo:
    def test_get_default_watchlist(self):
        conn = _fresh_db()
        tickers = repo.get_watchlist(conn)
        assert len(tickers) == 10
        assert "AAPL" in tickers

    def test_add_ticker(self):
        conn = _fresh_db()
        result = repo.add_to_watchlist(conn, "default", "PYPL")
        assert result is True
        tickers = repo.get_watchlist(conn)
        assert "PYPL" in tickers
        assert len(tickers) == 11

    def test_add_duplicate_ticker(self):
        conn = _fresh_db()
        result = repo.add_to_watchlist(conn, "default", "AAPL")
        assert result is False
        tickers = repo.get_watchlist(conn)
        assert len(tickers) == 10

    def test_remove_ticker(self):
        conn = _fresh_db()
        result = repo.remove_from_watchlist(conn, "default", "AAPL")
        assert result is True
        tickers = repo.get_watchlist(conn)
        assert "AAPL" not in tickers
        assert len(tickers) == 9

    def test_remove_nonexistent_ticker(self):
        conn = _fresh_db()
        result = repo.remove_from_watchlist(conn, "default", "ZZZZ")
        assert result is False

    def test_watchlist_ordered_by_added_at(self):
        conn = _fresh_db()
        repo.add_to_watchlist(conn, "default", "PYPL")
        tickers = repo.get_watchlist(conn)
        assert tickers[-1] == "PYPL"


class TestPositionsRepo:
    def test_no_positions_initially(self):
        conn = _fresh_db()
        positions = repo.get_positions(conn)
        assert positions == []

    def test_upsert_new_position(self):
        conn = _fresh_db()
        repo.upsert_position(conn, "default", "AAPL", 10.0, 150.0)
        pos = repo.get_position(conn, "default", "AAPL")
        assert pos is not None
        assert pos["ticker"] == "AAPL"
        assert pos["quantity"] == 10.0
        assert pos["avg_cost"] == 150.0

    def test_upsert_updates_existing(self):
        conn = _fresh_db()
        repo.upsert_position(conn, "default", "AAPL", 10.0, 150.0)
        repo.upsert_position(conn, "default", "AAPL", 20.0, 155.0)
        pos = repo.get_position(conn, "default", "AAPL")
        assert pos["quantity"] == 20.0
        assert pos["avg_cost"] == 155.0

    def test_get_position_nonexistent(self):
        conn = _fresh_db()
        pos = repo.get_position(conn, "default", "ZZZZ")
        assert pos is None

    def test_delete_position(self):
        conn = _fresh_db()
        repo.upsert_position(conn, "default", "AAPL", 10.0, 150.0)
        repo.delete_position(conn, "default", "AAPL")
        pos = repo.get_position(conn, "default", "AAPL")
        assert pos is None

    def test_multiple_positions_ordered_by_ticker(self):
        conn = _fresh_db()
        repo.upsert_position(conn, "default", "MSFT", 5.0, 400.0)
        repo.upsert_position(conn, "default", "AAPL", 10.0, 150.0)
        positions = repo.get_positions(conn)
        assert len(positions) == 2
        assert positions[0]["ticker"] == "AAPL"
        assert positions[1]["ticker"] == "MSFT"


class TestTradesRepo:
    def test_record_trade(self):
        conn = _fresh_db()
        trade = repo.record_trade(conn, "default", "AAPL", "buy", 10.0, 150.0)
        assert trade["ticker"] == "AAPL"
        assert trade["side"] == "buy"
        assert trade["quantity"] == 10.0
        assert trade["price"] == 150.0
        assert "id" in trade
        assert "executed_at" in trade

    def test_get_trades(self):
        conn = _fresh_db()
        repo.record_trade(conn, "default", "AAPL", "buy", 10.0, 150.0)
        repo.record_trade(conn, "default", "GOOGL", "buy", 5.0, 175.0)
        trades = repo.get_trades(conn)
        assert len(trades) == 2

    def test_get_trades_ordered_by_time_desc(self):
        conn = _fresh_db()
        repo.record_trade(conn, "default", "AAPL", "buy", 10.0, 150.0)
        repo.record_trade(conn, "default", "GOOGL", "buy", 5.0, 175.0)
        trades = repo.get_trades(conn)
        assert trades[0]["executed_at"] >= trades[1]["executed_at"]

    def test_get_trades_with_limit(self):
        conn = _fresh_db()
        for i in range(5):
            repo.record_trade(conn, "default", "AAPL", "buy", 1.0, 150.0 + i)
        trades = repo.get_trades(conn, limit=3)
        assert len(trades) == 3

    def test_no_trades_initially(self):
        conn = _fresh_db()
        trades = repo.get_trades(conn)
        assert trades == []


class TestSnapshotsRepo:
    def test_record_snapshot(self):
        conn = _fresh_db()
        snap = repo.record_snapshot(conn, "default", 10500.0)
        assert snap["total_value"] == 10500.0
        assert "id" in snap
        assert "recorded_at" in snap

    def test_get_snapshots(self):
        conn = _fresh_db()
        repo.record_snapshot(conn, "default", 10000.0)
        repo.record_snapshot(conn, "default", 10500.0)
        snaps = repo.get_snapshots(conn)
        assert len(snaps) == 2

    def test_get_snapshots_with_limit(self):
        conn = _fresh_db()
        for i in range(10):
            repo.record_snapshot(conn, "default", 10000.0 + i * 100)
        snaps = repo.get_snapshots(conn, limit=5)
        assert len(snaps) == 5

    def test_no_snapshots_initially(self):
        conn = _fresh_db()
        snaps = repo.get_snapshots(conn)
        assert snaps == []


class TestChatMessagesRepo:
    def test_save_user_message(self):
        conn = _fresh_db()
        msg = repo.save_message(conn, "default", "user", "Hello")
        assert msg["role"] == "user"
        assert msg["content"] == "Hello"
        assert msg["actions"] is None
        assert "id" in msg

    def test_save_assistant_message_with_actions(self):
        conn = _fresh_db()
        actions = [{"type": "trade", "ticker": "AAPL", "side": "buy", "quantity": 10}]
        msg = repo.save_message(conn, "default", "assistant", "Done!", actions=actions)
        assert msg["actions"] == actions

    def test_get_messages(self):
        conn = _fresh_db()
        repo.save_message(conn, "default", "user", "Hello")
        repo.save_message(conn, "default", "assistant", "Hi there")
        msgs = repo.get_messages(conn)
        assert len(msgs) == 2

    def test_get_messages_deserializes_actions(self):
        conn = _fresh_db()
        actions = [{"type": "trade"}]
        repo.save_message(conn, "default", "assistant", "Done!", actions=actions)
        msgs = repo.get_messages(conn)
        assert msgs[0]["actions"] == actions

    def test_get_messages_with_limit(self):
        conn = _fresh_db()
        for i in range(10):
            repo.save_message(conn, "default", "user", f"Message {i}")
        msgs = repo.get_messages(conn, limit=5)
        assert len(msgs) == 5

    def test_no_messages_initially(self):
        conn = _fresh_db()
        msgs = repo.get_messages(conn)
        assert msgs == []
