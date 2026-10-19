"""LLM Adapter interface and provider implementations.

Supports OpenAI (default) and Anthropic (fallback).  Provider is selected
via ``AppConfig.ai_summary_provider``.  Every implementation returns a
plain-text completion string and a ``tokens_used`` integer so the caller
can log costs.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Result value-object
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LLMResponse:
    """Immutable container for an LLM call result."""
    text: str
    tokens_used: int
    provider: str
    model: str


# ---------------------------------------------------------------------------
# Abstract adapter
# ---------------------------------------------------------------------------

class LLMAdapter(ABC):
    """Provider-agnostic interface consumed by ``AISummaryService``."""

    @abstractmethod
    def complete(self, prompt: str, max_tokens: int = 300) -> LLMResponse:
        """Send *prompt* and return a structured response."""


# ---------------------------------------------------------------------------
# OpenAI implementation
# ---------------------------------------------------------------------------

class OpenAIAdapter(LLMAdapter):
    """Adapter for ``openai`` Python SDK (v1+)."""

    DEFAULT_MODEL = 'gpt-4o-mini'

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self._model = model or self.DEFAULT_MODEL
        self._api_key = api_key  # lazily passed to the client

    def _get_client(self) -> Any:
        try:
            import openai  # type: ignore[import-untyped]
        except ImportError as exc:
            raise RuntimeError(
                'openai package is not installed. Run: pip install openai'
            ) from exc
        return openai.OpenAI(api_key=self._api_key) if self._api_key else openai.OpenAI()

    def complete(self, prompt: str, max_tokens: int = 300) -> LLMResponse:
        client = self._get_client()
        response = client.chat.completions.create(
            model=self._model,
            messages=[{'role': 'user', 'content': prompt}],
            max_tokens=max_tokens,
            temperature=0.4,
        )
        choice = response.choices[0]
        usage = response.usage
        return LLMResponse(
            text=choice.message.content.strip(),
            tokens_used=usage.total_tokens if usage else 0,
            provider='openai',
            model=self._model,
        )


# ---------------------------------------------------------------------------
# Anthropic implementation (fallback)
# ---------------------------------------------------------------------------

class AnthropicAdapter(LLMAdapter):
    """Adapter for the ``anthropic`` Python SDK."""

    DEFAULT_MODEL = 'claude-haiku-4-20250414'

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self._model = model or self.DEFAULT_MODEL
        self._api_key = api_key

    def _get_client(self) -> Any:
        try:
            import anthropic  # type: ignore[import-untyped]
        except ImportError as exc:
            raise RuntimeError(
                'anthropic package is not installed. Run: pip install anthropic'
            ) from exc
        return anthropic.Anthropic(api_key=self._api_key) if self._api_key else anthropic.Anthropic()

    def complete(self, prompt: str, max_tokens: int = 300) -> LLMResponse:
        client = self._get_client()
        response = client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            messages=[{'role': 'user', 'content': prompt}],
        )
        text = ''.join(block.text for block in response.content if hasattr(block, 'text'))
        tokens_used = (response.usage.input_tokens + response.usage.output_tokens) if response.usage else 0
        return LLMResponse(
            text=text.strip(),
            tokens_used=tokens_used,
            provider='anthropic',
            model=self._model,
        )


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

_PROVIDERS: dict[str, type[LLMAdapter]] = {
    'openai': OpenAIAdapter,
    'anthropic': AnthropicAdapter,
}


def create_adapter(provider: str = 'openai', **kwargs: Any) -> LLMAdapter:
    """Instantiate an :class:`LLMAdapter` by provider name.

    Parameters
    ----------
    provider:
        One of ``"openai"`` or ``"anthropic"``.
    **kwargs:
        Forwarded to the adapter constructor (e.g. ``api_key``, ``model``).
    """
    cls = _PROVIDERS.get(provider.lower())
    if cls is None:
        raise ValueError(f'Unknown LLM provider: {provider!r}. Choose from {list(_PROVIDERS)}')
    return cls(**kwargs)
