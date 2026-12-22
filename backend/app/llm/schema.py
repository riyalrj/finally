"""Pydantic models for structured LLM output."""

from pydantic import BaseModel


class TradeAction(BaseModel):
    ticker: str
    side: str
    quantity: float


class WatchlistAction(BaseModel):
    ticker: str
    action: str


class LLMResponse(BaseModel):
    message: str
    trades: list[TradeAction] = []
    watchlist_changes: list[WatchlistAction] = []
