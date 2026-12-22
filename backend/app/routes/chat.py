"""Chat API route — LLM-powered trading assistant."""

import logging
import os

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.db import repositories as repo
from app.llm.client import call_llm
from app.llm.mock import mock_llm_response
from app.llm.prompt import build_messages, build_system_prompt

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    message: str


@router.post("/chat")
async def chat(request: Request, body: ChatRequest):
    conn = request.app.state.db
    price_cache = request.app.state.price_cache
    user_id = "default"

    repo.save_message(conn, user_id, "user", body.message)

    user_data = repo.get_user(conn, user_id)
    positions = repo.get_positions(conn, user_id)
    watchlist = repo.get_watchlist(conn, user_id)
    chat_history = repo.get_messages(conn, user_id, limit=20)

    positions_with_prices = []
    for pos in positions:
        current_price = price_cache.get_price(pos["ticker"])
        positions_with_prices.append({
            **pos,
            "current_price": current_price if current_price is not None else pos["avg_cost"],
        })

    watchlist_with_prices = []
    for ticker in watchlist:
        price = price_cache.get_price(ticker)
        watchlist_with_prices.append({"ticker": ticker, "price": price})

    total_value = user_data["cash_balance"]
    for p in positions_with_prices:
        total_value += p["quantity"] * p["current_price"]

    system_prompt = build_system_prompt(
        user_data, positions_with_prices, watchlist_with_prices, total_value
    )
    messages = build_messages(system_prompt, chat_history, body.message)

    use_mock = os.environ.get("LLM_MOCK", "").lower() == "true"
    if use_mock:
        llm_response = mock_llm_response(body.message)
    else:
        llm_response = call_llm(messages)

    trades_executed = []
    for trade in llm_response.trades:
        result = _execute_trade(conn, price_cache, user_id, trade.ticker, trade.side, trade.quantity)
        trades_executed.append(result)

    watchlist_changes = []
    for change in llm_response.watchlist_changes:
        result = _execute_watchlist_change(
            conn, request.app.state, user_id, change.ticker, change.action
        )
        watchlist_changes.append(result)

    actions = []
    if trades_executed:
        actions.extend({"type": "trade", **t} for t in trades_executed)
    if watchlist_changes:
        actions.extend({"type": "watchlist", **w} for w in watchlist_changes)

    repo.save_message(
        conn, user_id, "assistant", llm_response.message,
        actions=actions if actions else None,
    )

    return {
        "message": llm_response.message,
        "trades_executed": trades_executed,
        "watchlist_changes": watchlist_changes,
    }


def _execute_trade(
    conn, price_cache, user_id: str, ticker: str, side: str, quantity: float
) -> dict:
    price = price_cache.get_price(ticker)
    if price is None:
        return {
            "ticker": ticker, "side": side, "quantity": quantity,
            "price": 0, "status": "error", "error": f"No price available for {ticker}",
        }

    user = repo.get_user(conn, user_id)
    cost = quantity * price

    if side == "buy":
        if user["cash_balance"] < cost:
            return {
                "ticker": ticker, "side": side, "quantity": quantity,
                "price": price, "status": "error",
                "error": f"Insufficient cash: need ${cost:.2f}, have ${user['cash_balance']:.2f}",
            }
        repo.update_cash(conn, user_id, user["cash_balance"] - cost)
        existing = repo.get_position(conn, user_id, ticker)
        if existing:
            old_qty = existing["quantity"]
            old_cost = existing["avg_cost"]
            new_qty = old_qty + quantity
            new_avg = (old_qty * old_cost + quantity * price) / new_qty
            repo.upsert_position(conn, user_id, ticker, new_qty, new_avg)
        else:
            repo.upsert_position(conn, user_id, ticker, quantity, price)

    elif side == "sell":
        existing = repo.get_position(conn, user_id, ticker)
        if not existing or existing["quantity"] < quantity:
            held = existing["quantity"] if existing else 0
            return {
                "ticker": ticker, "side": side, "quantity": quantity,
                "price": price, "status": "error",
                "error": f"Insufficient shares: need {quantity}, have {held}",
            }
        repo.update_cash(conn, user_id, user["cash_balance"] + cost)
        new_qty = existing["quantity"] - quantity
        if new_qty <= 0:
            repo.delete_position(conn, user_id, ticker)
        else:
            repo.upsert_position(conn, user_id, ticker, new_qty, existing["avg_cost"])
    else:
        return {
            "ticker": ticker, "side": side, "quantity": quantity,
            "price": price, "status": "error", "error": f"Invalid side: {side}",
        }

    repo.record_trade(conn, user_id, ticker, side, quantity, price)
    return {
        "ticker": ticker, "side": side, "quantity": quantity,
        "price": price, "status": "success",
    }


def _execute_watchlist_change(conn, app_state, user_id: str, ticker: str, action: str) -> dict:
    if action == "add":
        added = repo.add_to_watchlist(conn, user_id, ticker)
        if added and hasattr(app_state, "market_source"):
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.ensure_future(app_state.market_source.add_ticker(ticker))
                else:
                    loop.run_until_complete(app_state.market_source.add_ticker(ticker))
            except Exception:
                logger.exception("Failed to add ticker to market source")
        return {
            "ticker": ticker, "action": action,
            "status": "success" if added else "already_exists",
        }
    elif action == "remove":
        removed = repo.remove_from_watchlist(conn, user_id, ticker)
        if removed and hasattr(app_state, "market_source"):
            import asyncio
            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.ensure_future(app_state.market_source.remove_ticker(ticker))
                else:
                    loop.run_until_complete(app_state.market_source.remove_ticker(ticker))
            except Exception:
                logger.exception("Failed to remove ticker from market source")
        return {
            "ticker": ticker, "action": action,
            "status": "success" if removed else "not_found",
        }
    return {"ticker": ticker, "action": action, "status": "error", "error": f"Invalid action: {action}"}
