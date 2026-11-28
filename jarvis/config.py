"""
config.py — Single source of truth for JARVIS paths, constants, and logging.

All paths are derived from this file's own location so the app works correctly
regardless of the current working directory at launch time.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Identity
# ---------------------------------------------------------------------------
APP_NAME: str = "JARVIS"
APP_VERSION: str = "0.1.0"

# ---------------------------------------------------------------------------
# AI provider settings
# ---------------------------------------------------------------------------
OLLAMA_BASE_URL: str = "http://localhost:11434"
OLLAMA_DEFAULT_MODEL: str = "gemma3:4b"

# ---------------------------------------------------------------------------
# Paths  (anchored to this file, NOT cwd)
# ---------------------------------------------------------------------------
# jarvis/ package root  →  d:\...\Jarvis_Personal_AI_Assistant\jarvis
PACKAGE_DIR: Path = Path(__file__).resolve().parent

# Project root  →  d:\...\Jarvis_Personal_AI_Assistant
PROJECT_ROOT: Path = PACKAGE_DIR.parent

DATA_DIR: Path = PACKAGE_DIR / "data"
LOGS_DIR: Path = PACKAGE_DIR / "logs"
DB_PATH: Path = DATA_DIR / "jarvis.db"
LOG_FILE: Path = LOGS_DIR / "jarvis.log"

# Create dirs at import time so they exist even after a fresh clone.
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
_LOG_FORMAT = "%(asctime)s  %(levelname)-8s  %(name)s — %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(level: int = logging.DEBUG) -> None:
    """Configure root logger: rotating file handler + console handler."""
    root = logging.getLogger()
    if root.handlers:
        # Already configured (e.g. called twice in tests) — skip.
        return

    root.setLevel(level)

    # --- File handler ---
    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(_LOG_FORMAT, _DATE_FORMAT))

    # --- Console handler ---
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter(_LOG_FORMAT, _DATE_FORMAT))

    root.addHandler(file_handler)
    root.addHandler(console_handler)
