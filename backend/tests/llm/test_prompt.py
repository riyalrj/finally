"""Tests for the system prompt builder."""

from app.llm.prompt import build_messages, build_system_prompt


class TestBuildSystemPrompt:
    def test_includes_cash(self):
        prompt = build_system_prompt(
            user_data={"cash_balance": 10000.0},
            positions_with_prices=[],
            watchlist_with_prices=[],
            total_value=10000.0,
        )
        assert "$10,000.00" in prompt

    def test_includes_positions(self):
        prompt = build_system_prompt(
            user_data={"cash_balance": 5000.0},
            positions_with_prices=[{
                "ticker": "AAPL", "quantity": 10, "avg_cost": 150.0,
                "current_price": 190.0,
            }],
            watchlist_with_prices=[],
            total_value=6900.0,
        )
        assert "AAPL" in prompt
        assert "10 shares" in prompt
        assert "$150.00" in prompt
        assert "$190.00" in prompt

    def test_includes_watchlist(self):
        prompt = build_system_prompt(
            user_data={"cash_balance": 10000.0},
            positions_with_prices=[],
            watchlist_with_prices=[
                {"ticker": "MSFT", "price": 400.0},
                {"ticker": "GOOGL", "price": None},
            ],
            total_value=10000.0,
        )
        assert "MSFT" in prompt
        assert "$400.00" in prompt
        assert "GOOGL" in prompt
        assert "unavailable" in prompt

    def test_no_positions(self):
        prompt = build_system_prompt(
            user_data={"cash_balance": 10000.0},
            positions_with_prices=[],
            watchlist_with_prices=[],
            total_value=10000.0,
        )
        assert "None" in prompt

    def test_contains_role(self):
        prompt = build_system_prompt(
            user_data={"cash_balance": 10000.0},
            positions_with_prices=[],
            watchlist_with_prices=[],
            total_value=10000.0,
        )
        assert "FinAlly" in prompt
        assert "trading assistant" in prompt


class TestBuildMessages:
    def test_basic_structure(self):
        msgs = build_messages("system prompt", [], "hello")
        assert len(msgs) == 2
        assert msgs[0]["role"] == "system"
        assert msgs[0]["content"] == "system prompt"
        assert msgs[1]["role"] == "user"
        assert msgs[1]["content"] == "hello"

    def test_with_history(self):
        history = [
            {"role": "assistant", "content": "hi back"},
            {"role": "user", "content": "hi"},
        ]
        msgs = build_messages("sys", history, "new message")
        assert len(msgs) == 4
        assert msgs[0]["role"] == "system"
        assert msgs[1]["role"] == "user"
        assert msgs[1]["content"] == "hi"
        assert msgs[2]["role"] == "assistant"
        assert msgs[2]["content"] == "hi back"
        assert msgs[3]["role"] == "user"
        assert msgs[3]["content"] == "new message"

    def test_empty_history(self):
        msgs = build_messages("sys", [], "question")
        assert len(msgs) == 2
