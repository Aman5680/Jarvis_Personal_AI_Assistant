"""
ui/main_window.py — JARVIS primary application window.

Step 1: embeds ChatPanel as the central widget and shows Ollama status
in the status bar. The status probe runs in a background QThread so the
window appears instantly. The dark Fusion palette from Step 0 is preserved.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QThread, QTimer, Signal
from PySide6.QtGui import QCloseEvent, QColor, QPalette
from PySide6.QtWidgets import QApplication, QMainWindow

import config
from config import APP_NAME
from ai.ollama_provider import OllamaProvider
from core.conversation import Conversation
from ui.chat_panel import ChatPanel

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Dark palette (unchanged from Step 0)
# ---------------------------------------------------------------------------

def _build_dark_palette() -> QPalette:
    """Return a QPalette that gives Fusion a dark appearance."""
    dark = QColor(30, 30, 30)
    mid_dark = QColor(45, 45, 45)
    mid = QColor(60, 60, 60)
    light = QColor(80, 80, 80)
    text = QColor(220, 220, 220)
    bright_text = QColor(255, 255, 255)
    highlight = QColor(0, 120, 215)
    highlight_text = QColor(255, 255, 255)
    link = QColor(42, 130, 218)
    disabled_text = QColor(100, 100, 100)

    p = QPalette()
    p.setColor(QPalette.Window, dark)
    p.setColor(QPalette.WindowText, text)
    p.setColor(QPalette.Base, mid_dark)
    p.setColor(QPalette.AlternateBase, mid)
    p.setColor(QPalette.ToolTipBase, mid)
    p.setColor(QPalette.ToolTipText, text)
    p.setColor(QPalette.Text, text)
    p.setColor(QPalette.BrightText, bright_text)
    p.setColor(QPalette.PlaceholderText, disabled_text)
    p.setColor(QPalette.Button, mid)
    p.setColor(QPalette.ButtonText, text)
    p.setColor(QPalette.Light, light)
    p.setColor(QPalette.Midlight, mid)
    p.setColor(QPalette.Dark, dark)
    p.setColor(QPalette.Mid, mid)
    p.setColor(QPalette.Shadow, QColor(0, 0, 0))
    p.setColor(QPalette.Highlight, highlight)
    p.setColor(QPalette.HighlightedText, highlight_text)
    p.setColor(QPalette.Link, link)
    p.setColor(QPalette.LinkVisited, QColor(100, 160, 220))
    p.setColor(QPalette.Disabled, QPalette.Text, disabled_text)
    p.setColor(QPalette.Disabled, QPalette.ButtonText, disabled_text)
    p.setColor(QPalette.Disabled, QPalette.WindowText, disabled_text)
    p.setColor(QPalette.Disabled, QPalette.Highlight, light)
    p.setColor(QPalette.Disabled, QPalette.HighlightedText, disabled_text)
    return p


# ---------------------------------------------------------------------------
# Non-blocking Ollama status probe
# ---------------------------------------------------------------------------

class _StatusProbeWorker(QThread):
    """
    Probes OllamaProvider.is_available() off the main thread so the window
    appears immediately regardless of Ollama's response time.
    """

    result: Signal = Signal(bool, list)   # (is_available, model_names)

    def __init__(self, provider: OllamaProvider) -> None:
        super().__init__()
        self._provider = provider

    def run(self) -> None:
        available = self._provider.is_available()
        models: list[str] = []
        if available:
            try:
                models = self._provider.list_models()
            except Exception:
                pass
        self.result.emit(available, models)


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    """JARVIS primary application window — Step 1 (chat + Ollama status)."""

    def __init__(self) -> None:
        super().__init__()
        log.info("Initialising MainWindow")

        self._provider = OllamaProvider()
        self._conversation = Conversation()
        self._probe_worker: _StatusProbeWorker | None = None

        self._setup_window()
        self._setup_central_widget()
        self._setup_status_bar()

        # Probe Ollama 200 ms after the window appears so startup feels instant.
        QTimer.singleShot(200, self._probe_ollama)

        log.info("MainWindow ready")

    # ------------------------------------------------------------------
    # Setup helpers
    # ------------------------------------------------------------------

    def _setup_window(self) -> None:
        self.setWindowTitle(APP_NAME)
        self.resize(960, 680)
        self.setMinimumSize(640, 480)
        QApplication.setStyle("Fusion")
        QApplication.setPalette(_build_dark_palette())

    def _setup_central_widget(self) -> None:
        self._chat_panel = ChatPanel(
            self._provider, self._conversation, parent=self
        )
        self.setCentralWidget(self._chat_panel)

    def _setup_status_bar(self) -> None:
        self.statusBar().showMessage("Ollama: checking…")
        self.statusBar().setStyleSheet("color: #888888; font-size: 11px;")

    # ------------------------------------------------------------------
    # Ollama status probe
    # ------------------------------------------------------------------

    def _probe_ollama(self) -> None:
        self._probe_worker = _StatusProbeWorker(self._provider)
        self._probe_worker.result.connect(self._on_probe_result)
        self._probe_worker.start()

    def _on_probe_result(self, available: bool, models: list) -> None:
        if available:
            msg = f"Ollama: online  ·  model: {self._provider.model}"
            self.statusBar().setStyleSheet("color: #4caf50; font-size: 11px;")
        else:
            msg = "Ollama: offline  ·  start with: ollama serve"
            self.statusBar().setStyleSheet("color: #ff6b6b; font-size: 11px;")
            self._chat_panel.add_info_message(
                "Ollama is not running — messages won't be delivered until it starts.\n"
                "Run: ollama serve     (and: ollama pull gemma3:4b)"
            )

        self.statusBar().showMessage(msg)
        log.info("Status bar updated: %s", msg)

        if self._probe_worker is not None:
            self._probe_worker.deleteLater()
            self._probe_worker = None

    # ------------------------------------------------------------------
    # Clean shutdown — no "QThread destroyed while running" warnings
    # ------------------------------------------------------------------

    def closeEvent(self, event: QCloseEvent) -> None:
        """Stop all background threads before the window is destroyed."""
        log.info("MainWindow: closeEvent — stopping workers")

        # Stop the generation worker (may be streaming mid-response)
        self._chat_panel.stop_worker()

        # Stop the probe worker if it hasn't finished yet
        if self._probe_worker is not None and self._probe_worker.isRunning():
            self._probe_worker.result.disconnect()   # prevent stray signal delivery
            self._probe_worker.quit()
            self._probe_worker.wait(1000)

        super().closeEvent(event)
