from __future__ import annotations

import logging
from app.core.ai.base import LLMProvider, LLMResponse

logger = logging.getLogger(__name__)


class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "claude-3-5-haiku-20241022"):
        self.api_key = api_key
        self.model = model

    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 600,
        temperature: float = 0.7,
    ) -> LLMResponse:
        import anthropic

        client = anthropic.AsyncAnthropic(api_key=self.api_key)
        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system_prompt:
            kwargs["system"] = system_prompt

        response = await client.messages.create(**kwargs)
        content_text = ""
        for block in response.content:
            if hasattr(block, "text"):
                content_text += block.text

        tokens = response.usage.input_tokens + response.usage.output_tokens
        return LLMResponse(
            content=content_text.strip(),
            provider="anthropic",
            model=self.model,
            tokens_used=tokens,
            prompt_tokens=response.usage.input_tokens,
            completion_tokens=response.usage.output_tokens,
        )
