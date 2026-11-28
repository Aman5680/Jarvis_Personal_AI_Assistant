"""
ui/main_window.py — JARVIS main application window.

A minimal QMainWindow with a dark Fusion theme, a centered headline label,
and a status bar. This is the shell that future panels will be docked into.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QWidget, QVBoxLayout

from config import APP_NAME, APP_VERSION

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Dark palette helper
# ---------------------------------------------------------------------------

def _build_dark_palette() -> QPalette:
    """Return a QPalette that gives Fusion a dark appearance."""
    dark = QColor(30, 30, 30)
    mid_dark = QColor(45, 45, 45)
    mid = QColor(60, 60, 60)
    light = QColor(80, 80, 80)
    text = QColor(220, 220, 220)
    bright_text = QColor(255, 255, 255)
    highlight = QColor(0, 120, 215)        # Windows-blue accent
    highlight_text = QColor(255, 255, 255)
    link = QColor(42, 130, 218)
    disabled_text = QColor(100, 100, 100)

    p = QPalette()

    # Window & base surfaces
    p.setColor(QPalette.Window, dark)
    p.setColor(QPalette.WindowText, text)
    p.setColor(QPalette.Base, mid_dark)
    p.setColor(QPalette.AlternateBase, mid)
    p.setColor(QPalette.ToolTipBase, mid)
    p.setColor(QPalette.ToolTipText, text)

    # Text
    p.setColor(QPalette.Text, text)
    p.setColor(QPalette.BrightText, bright_text)
    p.setColor(QPalette.PlaceholderText, disabled_text)

    # Buttons
    p.setColor(QPalette.Button, mid)
    p.setColor(QPalette.ButtonText, text)

    # Borders / mid-tones
    p.setColor(QPalette.Light, light)
    p.setColor(QPalette.Midlight, mid)
    p.setColor(QPalette.Dark, dark)
    p.setColor(QPalette.Mid, mid)
    p.setColor(QPalette.Shadow, QColor(0, 0, 0))

    # Selection
    p.setColor(QPalette.Highlight, highlight)
    p.setColor(QPalette.HighlightedText, highlight_text)

    # Links
    p.setColor(QPalette.Link, link)
    p.setColor(QPalette.LinkVisited, QColor(100, 160, 220))

    # Disabled state
    p.setColor(QPalette.Disabled, QPalette.Text, disabled_text)
    p.setColor(QPalette.Disabled, QPalette.ButtonText, disabled_text)
    p.setColor(QPalette.Disabled, QPalette.WindowText, disabled_text)
    p.setColor(QPalette.Disabled, QPalette.Highlight, light)
    p.setColor(QPalette.Disabled, QPalette.HighlightedText, disabled_text)

    return p


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    """JARVIS primary window — Step 0 skeleton."""

    def __init__(self) -> None:
        super().__init__()
        log.info("Initialising MainWindow")
        self._setup_window()
        self._setup_central_widget()
        self._setup_status_bar()
        log.info("MainWindow ready")

    # ------------------------------------------------------------------
    # Private setup helpers
    # ------------------------------------------------------------------

    def _setup_window(self) -> None:
        self.setWindowTitle(APP_NAME)
        self.resize(900, 600)
        self.setMinimumSize(640, 400)

        # Apply Fusion + dark palette
        QApplication.setStyle("Fusion")
        QApplication.setPalette(_build_dark_palette())

    def _setup_central_widget(self) -> None:
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setAlignment(Qt.AlignCenter)

        headline = QLabel("JARVIS is alive")
        headline.setAlignment(Qt.AlignCenter)
        headline.setStyleSheet(
            "font-size: 36px; font-weight: 700; letter-spacing: 6px;"
            "color: #00bfff;"          # DeepSkyBlue — readable on dark bg
        )

        sub = QLabel(f"v{APP_VERSION} — Step 0 skeleton")
        sub.setAlignment(Qt.AlignCenter)
        sub.setStyleSheet("font-size: 13px; color: #888888; margin-top: 8px;")

        layout.addWidget(headline)
        layout.addWidget(sub)
        self.setCentralWidget(central)

    def _setup_status_bar(self) -> None:
        self.statusBar().showMessage("Ready")
        self.statusBar().setStyleSheet("color: #666666; font-size: 11px;")
