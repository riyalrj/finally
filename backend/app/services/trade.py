"""Trade execution service.

Shared by the portfolio route and the LLM chat route.
"""

import sqlite3

from app.db import repositories as repo
from app.market.cache import PriceCache


def execute_trade(
    conn: sqlite3.Connection,
    price_cache: PriceCache,
    user_id: str,
    ticker: str,
    side: str,
    quantity: float,
) -> dict:
    """Execute a market order and return the trade result with updated portfolio state.

    Raises ValueError on validation failure.
    """
    ticker = ticker.upper()
    side = side.lower()

    if side not in ("buy", "sell"):
        raise ValueError(f"Invalid side: {side}. Must be 'buy' or 'sell'.")

    if quantity <= 0:
        raise ValueError("Quantity must be positive.")

    current_price = price_cache.get_price(ticker)
    if current_price is None:
        raise ValueError(f"No price available for {ticker}. Is it on the watchlist?")

    user = repo.get_user(conn, user_id)
    if user is None:
        raise ValueError(f"User {user_id} not found.")

    cash = user["cash_balance"]

    if side == "buy":
        cost = quantity * current_price
        if cost > cash:
            raise ValueError(
                f"Insufficient cash. Need ${cost:.2f} but only have ${cash:.2f}."
            )
        new_cash = cash - cost

        position = repo.get_position(conn, user_id, ticker)
        if position:
            old_qty = position["quantity"]
            old_avg = position["avg_cost"]
            new_qty = old_qty + quantity
            new_avg = (old_qty * old_avg + quantity * current_price) / new_qty
        else:
            new_qty = quantity
            new_avg = current_price

        repo.update_cash(conn, user_id, new_cash)
        repo.upsert_position(conn, user_id, ticker, new_qty, new_avg)

    else:  # sell
        position = repo.get_position(conn, user_id, ticker)
        if position is None:
            raise ValueError(f"No position in {ticker} to sell.")

        if position["quantity"] < quantity:
            raise ValueError(
                f"Insufficient shares. Have {position['quantity']} but trying to sell {quantity}."
            )

        proceeds = quantity * current_price
        new_cash = cash + proceeds
        new_qty = position["quantity"] - quantity

        repo.update_cash(conn, user_id, new_cash)
        if new_qty > 0:
            repo.upsert_position(conn, user_id, ticker, new_qty, position["avg_cost"])
        else:
            repo.delete_position(conn, user_id, ticker)

    trade = repo.record_trade(conn, user_id, ticker, side, quantity, current_price)
    conn.commit()

    _record_portfolio_snapshot(conn, price_cache, user_id)

    return trade


def _record_portfolio_snapshot(
    conn: sqlite3.Connection, price_cache: PriceCache, user_id: str
) -> None:
    user = repo.get_user(conn, user_id)
    if user is None:
        return
    total = user["cash_balance"]
    for pos in repo.get_positions(conn, user_id):
        price = price_cache.get_price(pos["ticker"])
        if price is not None:
            total += pos["quantity"] * price
    repo.record_snapshot(conn, user_id, total)
    conn.commit()
