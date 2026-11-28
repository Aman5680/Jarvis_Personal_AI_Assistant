"""
ai/base.py — Abstract AI provider interface and shared exception hierarchy.

All provider implementations (Ollama, OpenAI, Gemini, …) must subclass
AIProvider and raise the exceptions defined here with provider-specific
messages. This keeps the UI completely decoupled from any single backend.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Iterator

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Exception hierarchy
# ---------------------------------------------------------------------------

class ProviderError(Exception):
    """Base class for all AI provider errors."""


class ProviderUnavailable(ProviderError):
    """
    The provider service cannot be reached (not running, network issue, …).

    Example messages:
        "Ollama is not running. Start it with: ollama serve"
        "OpenAI API is unreachable. Check your internet connection."
    """


class ModelNotFound(ProviderError):
    """
    The requested model is not available on this provider.

    Example messages:
        "Model 'gemma3:4b' not found. Run: ollama pull gemma3:4b"
        "Model 'gpt-5' does not exist on OpenAI."
    """


# ---------------------------------------------------------------------------
# Abstract base class
# ---------------------------------------------------------------------------

class AIProvider(ABC):
    """
    Abstract base class every AI provider must implement.

    A 'message' dict has the shape::

        {"role": "system" | "user" | "assistant", "content": str}
    """

    @abstractmethod
    def generate(
        self,
        messages: list[dict],
        stream: bool = True,
    ) -> Iterator[str]:
        """
        Yield text chunks for the given conversation messages.

        Raises:
            ProviderUnavailable: if the provider service cannot be reached.
            ModelNotFound: if the specified model is not available.
            ProviderError: for any other provider-level error.
        """

    @abstractmethod
    def list_models(self) -> list[str]:
        """Return a list of model names available on this provider."""

    @abstractmethod
    def is_available(self) -> bool:
        """
        Return True if the provider is reachable, False otherwise.
        This method MUST NOT raise under any circumstances.
        """
