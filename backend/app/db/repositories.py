"""CRUD operations for all FinAlly database tables."""

import json
import sqlite3
import uuid
from datetime import datetime, timezone


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_dict(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    return dict(row)


# --- User ---


def get_user(conn: sqlite3.Connection, user_id: str = "default") -> dict | None:
    row = conn.execute(
        "SELECT * FROM users_profile WHERE id = ?", (user_id,)
    ).fetchone()
    return _row_to_dict(row)


def update_cash(conn: sqlite3.Connection, user_id: str, new_balance: float) -> None:
    conn.execute(
        "UPDATE users_profile SET cash_balance = ? WHERE id = ?",
        (new_balance, user_id),
    )
    conn.commit()


# --- Watchlist ---


def get_watchlist(conn: sqlite3.Connection, user_id: str = "default") -> list[str]:
    rows = conn.execute(
        "SELECT ticker FROM watchlist WHERE user_id = ? ORDER BY added_at",
        (user_id,),
    ).fetchall()
    return [r["ticker"] for r in rows]


def add_to_watchlist(conn: sqlite3.Connection, user_id: str, ticker: str) -> bool:
    try:
        conn.execute(
            "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
            (uuid.uuid4().hex, user_id, ticker, _now()),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False


def remove_from_watchlist(conn: sqlite3.Connection, user_id: str, ticker: str) -> bool:
    cursor = conn.execute(
        "DELETE FROM watchlist WHERE user_id = ? AND ticker = ?",
        (user_id, ticker),
    )
    conn.commit()
    return cursor.rowcount > 0


# --- Positions ---


def get_positions(conn: sqlite3.Connection, user_id: str = "default") -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM positions WHERE user_id = ? ORDER BY ticker",
        (user_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def get_position(conn: sqlite3.Connection, user_id: str, ticker: str) -> dict | None:
    row = conn.execute(
        "SELECT * FROM positions WHERE user_id = ? AND ticker = ?",
        (user_id, ticker),
    ).fetchone()
    return _row_to_dict(row)


def upsert_position(
    conn: sqlite3.Connection,
    user_id: str,
    ticker: str,
    quantity: float,
    avg_cost: float,
) -> None:
    conn.execute(
        """INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at)
           VALUES (?, ?, ?, ?, ?, ?)
           ON CONFLICT(user_id, ticker)
           DO UPDATE SET quantity = ?, avg_cost = ?, updated_at = ?""",
        (
            uuid.uuid4().hex, user_id, ticker, quantity, avg_cost, _now(),
            quantity, avg_cost, _now(),
        ),
    )
    conn.commit()


def delete_position(conn: sqlite3.Connection, user_id: str, ticker: str) -> None:
    conn.execute(
        "DELETE FROM positions WHERE user_id = ? AND ticker = ?",
        (user_id, ticker),
    )
    conn.commit()


# --- Trades ---


def record_trade(
    conn: sqlite3.Connection,
    user_id: str,
    ticker: str,
    side: str,
    quantity: float,
    price: float,
) -> dict:
    trade_id = uuid.uuid4().hex
    executed_at = _now()
    conn.execute(
        """INSERT INTO trades (id, user_id, ticker, side, quantity, price, executed_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (trade_id, user_id, ticker, side, quantity, price, executed_at),
    )
    conn.commit()
    return {
        "id": trade_id,
        "user_id": user_id,
        "ticker": ticker,
        "side": side,
        "quantity": quantity,
        "price": price,
        "executed_at": executed_at,
    }


def get_trades(
    conn: sqlite3.Connection, user_id: str = "default", limit: int = 50
) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM trades WHERE user_id = ? ORDER BY executed_at DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]


# --- Portfolio Snapshots ---


def record_snapshot(
    conn: sqlite3.Connection, user_id: str, total_value: float
) -> dict:
    snapshot_id = uuid.uuid4().hex
    recorded_at = _now()
    conn.execute(
        """INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at)
           VALUES (?, ?, ?, ?)""",
        (snapshot_id, user_id, total_value, recorded_at),
    )
    conn.commit()
    return {
        "id": snapshot_id,
        "user_id": user_id,
        "total_value": total_value,
        "recorded_at": recorded_at,
    }


def get_snapshots(
    conn: sqlite3.Connection, user_id: str = "default", limit: int = 500
) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM portfolio_snapshots WHERE user_id = ? ORDER BY recorded_at DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]


# --- Chat Messages ---


def save_message(
    conn: sqlite3.Connection,
    user_id: str,
    role: str,
    content: str,
    actions: list[dict] | None = None,
) -> dict:
    message_id = uuid.uuid4().hex
    created_at = _now()
    actions_json = json.dumps(actions) if actions is not None else None
    conn.execute(
        """INSERT INTO chat_messages (id, user_id, role, content, actions, created_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (message_id, user_id, role, content, actions_json, created_at),
    )
    conn.commit()
    return {
        "id": message_id,
        "user_id": user_id,
        "role": role,
        "content": content,
        "actions": actions,
        "created_at": created_at,
    }


def get_messages(
    conn: sqlite3.Connection, user_id: str = "default", limit: int = 20
) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM chat_messages WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    results = []
    for r in rows:
        d = dict(r)
        if d["actions"] is not None:
            d["actions"] = json.loads(d["actions"])
        results.append(d)
    return results
