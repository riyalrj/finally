"""Tests for mock LLM responses."""

from app.llm.mock import mock_llm_response


class TestMockLLMResponse:
    def test_buy_order(self):
        r = mock_llm_response("Buy 5 shares of AAPL")
        assert len(r.trades) == 1
        assert r.trades[0].ticker == "AAPL"
        assert r.trades[0].side == "buy"
        assert r.trades[0].quantity == 5.0

    def test_sell_order(self):
        r = mock_llm_response("Sell 10 shares of TSLA")
        assert len(r.trades) == 1
        assert r.trades[0].ticker == "TSLA"
        assert r.trades[0].side == "sell"
        assert r.trades[0].quantity == 10.0

    def test_add_watchlist(self):
        r = mock_llm_response("Add PYPL to my watchlist")
        assert len(r.watchlist_changes) == 1
        assert r.watchlist_changes[0].ticker == "PYPL"
        assert r.watchlist_changes[0].action == "add"

    def test_remove_watchlist(self):
        r = mock_llm_response("Remove NFLX from watchlist")
        assert len(r.watchlist_changes) == 1
        assert r.watchlist_changes[0].ticker == "NFLX"
        assert r.watchlist_changes[0].action == "remove"

    def test_default_response(self):
        r = mock_llm_response("How is my portfolio doing?")
        assert r.trades == []
        assert r.watchlist_changes == []
        assert len(r.message) > 0

    def test_buy_default_quantity(self):
        r = mock_llm_response("Buy MSFT")
        assert r.trades[0].quantity == 10.0

    def test_buy_with_quantity(self):
        r = mock_llm_response("Buy 25 GOOGL")
        assert r.trades[0].quantity == 25.0
        assert r.trades[0].ticker == "GOOGL"
