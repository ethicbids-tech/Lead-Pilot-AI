from __future__ import annotations

import logging
from app.core.config import settings
from app.core.ai.base import LLMProvider
from app.core.ai.mock_provider import MockProvider
from app.core.ai.anthropic_provider import AnthropicProvider

logger = logging.getLogger(__name__)


def get_llm_provider(
    provider_name: str | None = None,
    model_name: str | None = None,
) -> LLMProvider:
    provider = (provider_name or settings.AI_PROVIDER).lower()
    model = model_name or settings.AI_MODEL

    if provider == "anthropic" and settings.AI_API_KEY:
        try:
            return AnthropicProvider(api_key=settings.AI_API_KEY, model=model)
        except Exception as e:
            logger.warning(f"Failed to initialize Anthropic provider: {e}. Falling back to MockProvider.")
            return MockProvider(model=model)

    # Built-in robust educational AI generator (works offline, zero cost, testing friendly)
    return MockProvider(model=model)
