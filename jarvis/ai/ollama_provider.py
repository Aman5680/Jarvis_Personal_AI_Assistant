"""
ai/ollama_provider.py — Ollama AI provider using httpx (no Ollama SDK).

Talks directly to the Ollama REST API so we have full control over
timeouts, streaming, and error handling. All errors are translated to the
generic exception classes in ai.base so the UI never sees Ollama internals.
"""

from __future__ import annotations

import json
import logging
from typing import Iterator

import httpx

import config
from ai.base import AIProvider, ModelNotFound, ProviderError, ProviderUnavailable

log = logging.getLogger(__name__)

# 5 s to connect/write; unlimited read timeout for long streaming responses.
_STREAM_TIMEOUT = httpx.Timeout(5.0, read=None)
# Short timeout used only for the availability probe.
_PROBE_TIMEOUT = httpx.Timeout(2.0)


class OllamaProvider(AIProvider):
    """
    AI provider backed by a locally running Ollama instance.

    Configuration is read from config.py but can be overridden per-instance
    for testing or future multi-model support.
    """

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        self._base_url: str = (base_url or config.OLLAMA_BASE_URL).rstrip("/")
        self._model: str = model or config.OLLAMA_DEFAULT_MODEL
        log.debug(
            "OllamaProvider ready — base_url=%s  model=%s",
            self._base_url, self._model,
        )

    @property
    def model(self) -> str:
        return self._model

    # ------------------------------------------------------------------
    # AIProvider interface
    # ------------------------------------------------------------------

    def is_available(self) -> bool:
        """Probe GET /api/tags with a 2 s timeout. Never raises."""
        try:
            with httpx.Client(timeout=_PROBE_TIMEOUT) as client:
                r = client.get(f"{self._base_url}/api/tags")
                return r.status_code == 200
        except Exception:
            return False

    def list_models(self) -> list[str]:
        """Return names of all models available in this Ollama instance."""
        try:
            with httpx.Client(timeout=_STREAM_TIMEOUT) as client:
                r = client.get(f"{self._base_url}/api/tags")
                r.raise_for_status()
                data = r.json()
                return [m["name"] for m in data.get("models", [])]
        except httpx.ConnectError as exc:
            raise ProviderUnavailable(
                "Ollama is not running. Start it with: ollama serve"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise ProviderError(
                f"Ollama returned HTTP {exc.response.status_code}"
            ) from exc
        except Exception as exc:
            raise ProviderError(f"Could not list Ollama models: {exc}") from exc

    def generate(
        self,
        messages: list[dict],
        stream: bool = True,
    ) -> Iterator[str]:
        """
        Stream a chat completion from Ollama, yielding one text chunk at a time.

        Uses POST /api/chat with stream=true and parses NDJSON line by line.

        Raises:
            ProviderUnavailable: Ollama process is not reachable.
            ModelNotFound: model hasn't been pulled yet.
            ProviderError: any other Ollama-side error.
        """
        url = f"{self._base_url}/api/chat"
        payload = {
            "model": self._model,
            "messages": messages,
            "stream": True,
        }
        log.debug(
            "OllamaProvider.generate — model=%s  messages=%d",
            self._model, len(messages),
        )

        try:
            with httpx.Client(timeout=_STREAM_TIMEOUT) as client:
                with client.stream("POST", url, json=payload) as response:
                    if response.status_code == 404:
                        raise ModelNotFound(
                            f"Model '{self._model}' not found on Ollama. "
                            f"Run: ollama pull {self._model}"
                        )
                    response.raise_for_status()

                    for line in response.iter_lines():
                        if not line:
                            continue
                        try:
                            data = json.loads(line)
                        except json.JSONDecodeError:
                            log.warning("Ollama: unparseable line: %r", line)
                            continue

                        if data.get("done"):
                            log.debug("OllamaProvider: stream complete")
                            break

                        content = data.get("message", {}).get("content", "")
                        if content:
                            yield content

        except httpx.ConnectError as exc:
            raise ProviderUnavailable(
                "Ollama is not running. Start it with: ollama serve"
            ) from exc
        except (ModelNotFound, ProviderUnavailable):
            # Already the right type — re-raise without wrapping.
            raise
        except httpx.HTTPStatusError as exc:
            raise ProviderError(
                f"Ollama HTTP {exc.response.status_code}: "
                f"{exc.response.text[:200]}"
            ) from exc
        except Exception as exc:
            raise ProviderError(f"Unexpected Ollama error: {exc}") from exc
