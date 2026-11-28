#!/usr/bin/env python
"""
tests/test_ollama.py — Standalone smoke test for OllamaProvider.

Run from the project root (no pytest, no activation needed):

    .venv\\Scripts\\python.exe jarvis\\tests\\test_ollama.py

Exits 0 on success (including graceful offline case), 1 on unexpected error.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

# ---------------------------------------------------------------------------
# Path bootstrap — adds jarvis/ to sys.path so all package imports work
# regardless of the current working directory when this script is invoked.
# ---------------------------------------------------------------------------
_JARVIS_ROOT = Path(__file__).resolve().parent.parent   # …/Jarvis_Personal_AI_Assistant/jarvis/
if str(_JARVIS_ROOT) not in sys.path:
    sys.path.insert(0, str(_JARVIS_ROOT))

# ---------------------------------------------------------------------------
# Standard imports (after path bootstrap)
# ---------------------------------------------------------------------------
import config                                                      # noqa: E402
config.setup_logging()                                             # sets up logs/jarvis.log

from ai.base import ModelNotFound, ProviderError, ProviderUnavailable   # noqa: E402
from ai.ollama_provider import OllamaProvider                           # noqa: E402

DIVIDER = "─" * 60


def main() -> int:
    provider = OllamaProvider()

    print(f"\n{DIVIDER}")
    print("  JARVIS — OllamaProvider smoke test")
    print(f"  Base URL : {provider._base_url}")
    print(f"  Model    : {provider._model}")
    print(DIVIDER)

    # ------------------------------------------------------------------
    # 1. Availability check
    # ------------------------------------------------------------------
    print("\n[1] is_available() ...")
    available = provider.is_available()
    print(f"    {'✓ online' if available else '✗ offline'}")

    if not available:
        print("\n    Ollama is not running — skipping remaining tests.")
        print("    To start Ollama: ollama serve")
        print(f"    To pull model : ollama pull {provider._model}")
        print(f"\n{DIVIDER}\n")
        return 0   # expected condition, not a script error

    # ------------------------------------------------------------------
    # 2. List models
    # ------------------------------------------------------------------
    print("\n[2] list_models() ...")
    try:
        models = provider.list_models()
        if models:
            for m in models:
                print(f"    • {m}")
        else:
            print("    (no models pulled yet — run: ollama pull gemma3:4b)")
    except ProviderError as exc:
        print(f"    ERROR: {exc}")
        return 1

    # ------------------------------------------------------------------
    # 3. Streaming generation
    # ------------------------------------------------------------------
    print("\n[3] generate() — streaming ...")
    prompt = "Say hi in one short sentence."
    messages = [
        {"role": "system",  "content": "You are a concise assistant."},
        {"role": "user",    "content": prompt},
    ]
    print(f"    Prompt  : {prompt!r}")
    print("    Response: ", end="", flush=True)

    t0 = time.monotonic()
    full_response = ""
    try:
        for chunk in provider.generate(messages):
            print(chunk, end="", flush=True)
            full_response += chunk
    except ModelNotFound as exc:
        print(f"\n    MODEL NOT FOUND: {exc}")
        return 1
    except ProviderUnavailable as exc:
        print(f"\n    PROVIDER UNAVAILABLE: {exc}")
        return 1
    except ProviderError as exc:
        print(f"\n    ERROR: {exc}")
        return 1

    elapsed = time.monotonic() - t0
    print(f"\n    ({elapsed:.2f} s · {len(full_response)} chars)")

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    print(f"\n{DIVIDER}")
    print("  All tests passed ✓")
    print(f"{DIVIDER}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
