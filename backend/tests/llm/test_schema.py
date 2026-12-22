"""Tests for LLM structured output Pydantic models."""

from app.llm.schema import LLMResponse, TradeAction, WatchlistAction


class TestTradeAction:
    def test_basic(self):
        t = TradeAction(ticker="AAPL", side="buy", quantity=10)
        assert t.ticker == "AAPL"
        assert t.side == "buy"
        assert t.quantity == 10

    def test_fractional(self):
        t = TradeAction(ticker="TSLA", side="sell", quantity=0.5)
        assert t.quantity == 0.5


class TestWatchlistAction:
    def test_add(self):
        w = WatchlistAction(ticker="PYPL", action="add")
        assert w.ticker == "PYPL"
        assert w.action == "add"

    def test_remove(self):
        w = WatchlistAction(ticker="PYPL", action="remove")
        assert w.action == "remove"


class TestLLMResponse:
    def test_message_only(self):
        r = LLMResponse(message="Hello")
        assert r.message == "Hello"
        assert r.trades == []
        assert r.watchlist_changes == []

    def test_with_trades(self):
        r = LLMResponse(
            message="Buying AAPL",
            trades=[TradeAction(ticker="AAPL", side="buy", quantity=5)],
        )
        assert len(r.trades) == 1
        assert r.trades[0].ticker == "AAPL"

    def test_with_watchlist(self):
        r = LLMResponse(
            message="Adding PYPL",
            watchlist_changes=[WatchlistAction(ticker="PYPL", action="add")],
        )
        assert len(r.watchlist_changes) == 1

    def test_from_json(self):
        raw = '{"message": "test", "trades": [{"ticker": "MSFT", "side": "buy", "quantity": 3}]}'
        r = LLMResponse.model_validate_json(raw)
        assert r.message == "test"
        assert r.trades[0].ticker == "MSFT"

    def test_from_json_minimal(self):
        raw = '{"message": "just a message"}'
        r = LLMResponse.model_validate_json(raw)
        assert r.trades == []
        assert r.watchlist_changes == []

    def test_full_roundtrip(self):
        r = LLMResponse(
            message="Done",
            trades=[TradeAction(ticker="AAPL", side="buy", quantity=10)],
            watchlist_changes=[WatchlistAction(ticker="PYPL", action="add")],
        )
        json_str = r.model_dump_json()
        r2 = LLMResponse.model_validate_json(json_str)
        assert r2.message == r.message
        assert len(r2.trades) == 1
        assert len(r2.watchlist_changes) == 1
