"""Tests for database schema initialization and seed data."""

import sqlite3

from app.db.schema import DEFAULT_TICKERS, init_db


def _make_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    return conn


class TestInitDb:
    def test_creates_all_tables(self):
        conn = _make_conn()
        init_db(conn)
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        table_names = sorted(r["name"] for r in tables)
        expected = sorted([
            "chat_messages",
            "portfolio_snapshots",
            "positions",
            "trades",
            "users_profile",
            "watchlist",
        ])
        assert table_names == expected

    def test_seeds_default_user(self):
        conn = _make_conn()
        init_db(conn)
        user = conn.execute(
            "SELECT * FROM users_profile WHERE id = 'default'"
        ).fetchone()
        assert user is not None
        assert user["cash_balance"] == 10000.0
        assert user["created_at"] is not None

    def test_seeds_default_watchlist(self):
        conn = _make_conn()
        init_db(conn)
        rows = conn.execute(
            "SELECT ticker FROM watchlist WHERE user_id = 'default' ORDER BY ticker"
        ).fetchall()
        tickers = sorted(r["ticker"] for r in rows)
        assert tickers == sorted(DEFAULT_TICKERS)

    def test_idempotent_double_init(self):
        conn = _make_conn()
        init_db(conn)
        init_db(conn)
        users = conn.execute("SELECT COUNT(*) as cnt FROM users_profile").fetchone()
        assert users["cnt"] == 1
        wl = conn.execute("SELECT COUNT(*) as cnt FROM watchlist").fetchone()
        assert wl["cnt"] == len(DEFAULT_TICKERS)

    def test_watchlist_entries_have_unique_ids(self):
        conn = _make_conn()
        init_db(conn)
        rows = conn.execute("SELECT id FROM watchlist").fetchall()
        ids = [r["id"] for r in rows]
        assert len(ids) == len(set(ids))

    def test_tables_start_empty_except_seeds(self):
        conn = _make_conn()
        init_db(conn)
        for table in ["positions", "trades", "portfolio_snapshots", "chat_messages"]:
            count = conn.execute(f"SELECT COUNT(*) as cnt FROM {table}").fetchone()
            assert count["cnt"] == 0, f"{table} should be empty after init"
