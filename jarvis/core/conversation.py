"""
core/conversation.py — In-memory conversation history manager.

Keeps a sliding window of the most recent messages so the context stays
within model token limits. The system prompt is always the first message
and is never trimmed.
"""

from __future__ import annotations

import logging

log = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "You are JARVIS, a friendly and highly capable personal AI assistant. "
    "Reply in the same language the user writes in, including Hinglish "
    "(a natural mix of Hindi and English). "
    "Be concise, helpful, and conversational."
)

# Maximum number of *non-system* messages retained (user + assistant turns).
# Oldest messages are dropped first; the system prompt is never dropped.
MAX_HISTORY: int = 20


class Conversation:
    """
    Manages a list of chat messages with automatic history trimming.

    Usage::

        conv = Conversation()
        conv.add_user("Hello!")
        messages = conv.messages()   # pass to provider.generate()
        conv.add_assistant("Hi there!")

    ``messages()`` always starts with the system prompt followed by the
    most recent ``max_history`` messages.
    """

    def __init__(
        self,
        system_prompt: str = _SYSTEM_PROMPT,
        max_history: int = MAX_HISTORY,
    ) -> None:
        self._system_prompt = system_prompt
        self._max_history = max_history
        self._history: list[dict] = []   # excludes the system message

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def add_user(self, text: str) -> None:
        """Append a user message and trim history if needed."""
        self._history.append({"role": "user", "content": text})
        self._trim()

    def add_assistant(self, text: str) -> None:
        """Append an assistant message."""
        self._history.append({"role": "assistant", "content": text})
        self._trim()

    def messages(self) -> list[dict]:
        """Return the full message list ready to pass to any AIProvider."""
        return [{"role": "system", "content": self._system_prompt}] + self._history

    def clear(self) -> None:
        """Reset conversation history (keeps the system prompt)."""
        self._history.clear()
        log.debug("Conversation cleared")

    def __len__(self) -> int:
        """Number of non-system messages in history."""
        return len(self._history)

    # ------------------------------------------------------------------
    # Private
    # ------------------------------------------------------------------

    def _trim(self) -> None:
        if len(self._history) > self._max_history:
            dropped = len(self._history) - self._max_history
            self._history = self._history[dropped:]
            log.debug("Conversation trimmed: dropped %d old messages", dropped)
