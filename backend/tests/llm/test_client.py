"""Tests for LLM client with mocked litellm."""

from unittest.mock import MagicMock, patch

from app.llm.client import call_llm
from app.llm.schema import LLMResponse


class TestCallLLM:
    @patch("app.llm.client.completion")
    def test_successful_call(self, mock_completion):
        mock_choice = MagicMock()
        mock_choice.message.content = '{"message": "Hello from LLM", "trades": [], "watchlist_changes": []}'
        mock_completion.return_value = MagicMock(choices=[mock_choice])

        result = call_llm([{"role": "user", "content": "hi"}])

        assert isinstance(result, LLMResponse)
        assert result.message == "Hello from LLM"
        assert result.trades == []
        mock_completion.assert_called_once()

    @patch("app.llm.client.completion")
    def test_with_trades(self, mock_completion):
        mock_choice = MagicMock()
        mock_choice.message.content = (
            '{"message": "Buying", "trades": [{"ticker": "AAPL", "side": "buy", "quantity": 5}]}'
        )
        mock_completion.return_value = MagicMock(choices=[mock_choice])

        result = call_llm([{"role": "user", "content": "buy aapl"}])

        assert len(result.trades) == 1
        assert result.trades[0].ticker == "AAPL"

    @patch("app.llm.client.completion")
    def test_api_error_returns_fallback(self, mock_completion):
        mock_completion.side_effect = Exception("API timeout")

        result = call_llm([{"role": "user", "content": "hi"}])

        assert isinstance(result, LLMResponse)
        assert "error" in result.message.lower()
        assert result.trades == []

    @patch("app.llm.client.completion")
    def test_malformed_json_returns_fallback(self, mock_completion):
        mock_choice = MagicMock()
        mock_choice.message.content = "not valid json at all"
        mock_completion.return_value = MagicMock(choices=[mock_choice])

        result = call_llm([{"role": "user", "content": "hi"}])

        assert isinstance(result, LLMResponse)
        assert "error" in result.message.lower()

    @patch("app.llm.client.completion")
    def test_passes_correct_model(self, mock_completion):
        mock_choice = MagicMock()
        mock_choice.message.content = '{"message": "ok"}'
        mock_completion.return_value = MagicMock(choices=[mock_choice])

        call_llm([{"role": "user", "content": "test"}])

        call_kwargs = mock_completion.call_args
        assert call_kwargs.kwargs["model"] == "openrouter/openai/gpt-oss-120b"
        assert call_kwargs.kwargs["response_format"] == LLMResponse
        assert call_kwargs.kwargs["extra_body"] == {"provider": {"order": ["cerebras"]}}
