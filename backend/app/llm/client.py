"""LLM client for calling OpenRouter via LiteLLM with Cerebras inference."""

import logging

from litellm import completion

from .schema import LLMResponse

logger = logging.getLogger(__name__)

MODEL = "openrouter/openai/gpt-oss-120b"
EXTRA_BODY = {"provider": {"order": ["cerebras"]}}


def call_llm(messages: list[dict]) -> LLMResponse:
    try:
        response = completion(
            model=MODEL,
            messages=messages,
            response_format=LLMResponse,
            reasoning_effort="low",
            extra_body=EXTRA_BODY,
        )
        content = response.choices[0].message.content
        return LLMResponse.model_validate_json(content)
    except Exception:
        logger.exception("LLM call failed")
        return LLMResponse(
            message="I encountered an error processing your request. Please try again.",
        )
