"""LLM integration for FinAlly chat assistant.

Public API:
    LLMResponse       - Pydantic model for structured LLM output
    TradeAction        - Pydantic model for a trade instruction
    WatchlistAction    - Pydantic model for a watchlist change
    call_llm           - Call the LLM and return parsed structured output
    mock_llm_response  - Deterministic mock for testing
    build_system_prompt - Build the system prompt with portfolio context
    build_messages     - Construct the full messages array for the LLM
"""

from .client import call_llm
from .mock import mock_llm_response
from .prompt import build_messages, build_system_prompt
from .schema import LLMResponse, TradeAction, WatchlistAction

__all__ = [
    "LLMResponse",
    "TradeAction",
    "WatchlistAction",
    "call_llm",
    "mock_llm_response",
    "build_system_prompt",
    "build_messages",
]
