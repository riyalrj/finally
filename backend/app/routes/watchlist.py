"""Watchlist API routes."""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.db import repositories as repo

router = APIRouter(prefix="/api/watchlist", tags=["watchlist"])


class AddTickerRequest(BaseModel):
    ticker: str


@router.get("")
async def get_watchlist(request: Request) -> dict:
    conn = request.app.state.db
    price_cache = request.app.state.price_cache
    tickers = repo.get_watchlist(conn)

    enriched = []
    for ticker in tickers:
        update = price_cache.get(ticker)
        if update:
            enriched.append(update.to_dict())
        else:
            enriched.append({
                "ticker": ticker,
                "price": None,
                "previous_price": None,
                "change": None,
                "change_percent": None,
                "direction": "flat",
            })

    return {"tickers": enriched}


@router.post("")
async def add_ticker(request: Request, body: AddTickerRequest) -> dict:
    conn = request.app.state.db
    market_source = request.app.state.market_source
    ticker = body.ticker.upper()

    added = repo.add_to_watchlist(conn, "default", ticker)
    if added:
        await market_source.add_ticker(ticker)

    return {"success": True, "ticker": ticker}


@router.delete("/{ticker}")
async def remove_ticker(request: Request, ticker: str) -> dict:
    conn = request.app.state.db
    market_source = request.app.state.market_source
    ticker = ticker.upper()

    removed = repo.remove_from_watchlist(conn, "default", ticker)
    if removed:
        await market_source.remove_ticker(ticker)

    return {"success": True, "ticker": ticker}
