"""Portfolio snapshot background task."""

import asyncio
import logging
import sqlite3

from app.db import repositories as repo
from app.market.cache import PriceCache

logger = logging.getLogger(__name__)


def calculate_total_value(
    conn: sqlite3.Connection, price_cache: PriceCache, user_id: str = "default"
) -> float:
    user = repo.get_user(conn, user_id)
    if user is None:
        return 0.0
    total = user["cash_balance"]
    for pos in repo.get_positions(conn, user_id):
        price = price_cache.get_price(pos["ticker"])
        if price is not None:
            total += pos["quantity"] * price
    return total


async def _snapshot_loop(
    conn: sqlite3.Connection,
    price_cache: PriceCache,
    interval: float,
    user_id: str = "default",
) -> None:
    while True:
        try:
            await asyncio.sleep(interval)
            total = calculate_total_value(conn, price_cache, user_id)
            repo.record_snapshot(conn, user_id, total)
            conn.commit()
            logger.debug("Recorded portfolio snapshot: %.2f", total)
        except asyncio.CancelledError:
            logger.info("Snapshot task cancelled")
            break
        except Exception:
            logger.exception("Error recording portfolio snapshot")


def start_snapshot_task(
    conn: sqlite3.Connection,
    price_cache: PriceCache,
    interval: float = 30.0,
) -> asyncio.Task:
    return asyncio.create_task(_snapshot_loop(conn, price_cache, interval))
