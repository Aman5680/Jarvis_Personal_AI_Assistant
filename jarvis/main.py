"""
main.py — JARVIS entry point.

Usage (from project root, with venv active):
    python jarvis/main.py
    -- or --
    .venv\Scripts\python.exe jarvis\main.py
"""

from __future__ import annotations

import sys

# config must be imported before anything else so logging & dirs are ready.
import config
from config import APP_NAME

config.setup_logging()

import logging
log = logging.getLogger(__name__)

from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow


def main() -> int:
    log.info("=" * 60)
    log.info(f"Starting {APP_NAME}")
    log.info("=" * 60)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)

    window = MainWindow()
    window.show()

    log.info("Event loop starting")
    exit_code = app.exec()
    log.info(f"{APP_NAME} exited with code {exit_code}")
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
