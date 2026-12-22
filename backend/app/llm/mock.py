"""Deterministic mock LLM responses for testing."""

import re

from .schema import LLMResponse, TradeAction, WatchlistAction

DEFAULT_TICKERS = {"AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"}

TICKER_PATTERN = re.compile(r"\b([A-Z]{1,5})\b")


def _extract_ticker(text: str) -> str | None:
    for match in TICKER_PATTERN.finditer(text):
        candidate = match.group(1)
        if candidate in DEFAULT_TICKERS or len(candidate) >= 2:
            skip = {
                "BUY", "SELL", "ADD", "THE", "AND", "FOR", "CAN", "YOU", "HOW", "WHAT",
                "MY", "OF", "TO", "FROM", "IS", "IT", "IN", "AT", "ON", "OR", "DO", "SO",
                "UP", "IF", "BE", "AS", "NO", "GO", "ALL", "GET", "HAS", "HAD", "NOT",
                "HIS", "HER", "WAS", "ONE", "OUR", "OUT", "ARE", "BUT", "WHO", "NEW",
                "NOW", "OLD", "SEE", "WAY", "MAY", "SAY", "SHE", "TWO", "SET",
                "SHARES", "SHARE",
            }
            if candidate not in skip:
                return candidate
    return None


def _extract_quantity(text: str) -> float:
    qty_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:shares?)?", text)
    if qty_match:
        return float(qty_match.group(1))
    return 10.0


def mock_llm_response(user_message: str) -> LLMResponse:
    text = user_message.upper()
    ticker = _extract_ticker(user_message.upper())

    if "BUY" in text and ticker:
        qty = _extract_quantity(user_message)
        return LLMResponse(
            message=f"Executing buy order for {qty:.0f} shares of {ticker}.",
            trades=[TradeAction(ticker=ticker, side="buy", quantity=qty)],
        )

    if "SELL" in text and ticker:
        qty = _extract_quantity(user_message)
        return LLMResponse(
            message=f"Executing sell order for {qty:.0f} shares of {ticker}.",
            trades=[TradeAction(ticker=ticker, side="sell", quantity=qty)],
        )

    if "ADD" in text and ticker:
        return LLMResponse(
            message=f"Adding {ticker} to your watchlist.",
            watchlist_changes=[WatchlistAction(ticker=ticker, action="add")],
        )

    if "REMOVE" in text and ticker:
        return LLMResponse(
            message=f"Removing {ticker} from your watchlist.",
            watchlist_changes=[WatchlistAction(ticker=ticker, action="remove")],
        )

    return LLMResponse(
        message=(
            "Your portfolio is currently valued with a mix of positions. "
            "Consider diversifying across sectors to manage risk. "
            "Let me know if you'd like to make any trades or watchlist changes."
        ),
    )
