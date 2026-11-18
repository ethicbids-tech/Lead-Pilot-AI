from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str
    tokens_used: int
    prompt_tokens: int = 0
    completion_tokens: int = 0


class LLMProvider(Protocol):
    async def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 600,
        temperature: float = 0.7,
    ) -> LLMResponse:
        """Generate response from LLM."""
        ...
