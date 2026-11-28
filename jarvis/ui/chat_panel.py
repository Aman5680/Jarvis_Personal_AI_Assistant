"""
ui/chat_panel.py — JARVIS streaming chat panel widget.

Contains:
  _GenerateWorker (QThread)
      Runs provider.generate() off the main thread, emitting chunk_ready,
      finished, and error signals. Provides a stop() method that gracefully
      waits for the thread to finish before the window closes, preventing
      "QThread destroyed while still running" warnings.

  ChatPanel (QWidget)
      Full chat UI: scrollable display, text input, Send button.
      Owns a Conversation and an AIProvider; manages the worker lifecycle.
"""

from __future__ import annotations

import html
import logging

from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtGui import QColor, QFont, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ai.base import AIProvider, ModelNotFound, ProviderError, ProviderUnavailable
from core.conversation import Conversation

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Background worker
# ---------------------------------------------------------------------------

class _GenerateWorker(QThread):
    """
    Runs provider.generate() in a background QThread.

    Signals
    -------
    chunk_ready(str)
        Emitted for each streamed text chunk from the provider.
    finished()
        Always emitted when run() returns — success, error, or cancellation.
    error(str)
        Emitted when a ProviderError (or subclass) is raised. finished() is
        still emitted afterwards via the finally block.
    """

    chunk_ready: Signal = Signal(str)
    finished: Signal = Signal()
    error: Signal = Signal(str)

    def __init__(
        self,
        provider: AIProvider,
        messages: list[dict],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._provider = provider
        self._messages = messages
        self._stop_requested: bool = False   # set by main thread; GIL makes bool writes atomic

    def stop(self) -> None:
        """
        Signal the worker to stop and block until it has fully finished.

        Safe to call from the main thread (e.g. from closeEvent).
        Falls back to terminate() after a 3-second grace period so the
        window never hangs waiting for a slow network response.
        """
        self._stop_requested = True
        self.quit()                 # ask the thread's event loop to exit
        if not self.wait(3000):     # give it 3 s to finish cleanly
            log.warning("GenerateWorker: did not stop in 3 s — terminating")
            self.terminate()
            self.wait()

    def run(self) -> None:
        gen = self._provider.generate(self._messages)
        try:
            for chunk in gen:
                if self._stop_requested:
                    log.debug("GenerateWorker: stop requested — breaking")
                    break
                self.chunk_ready.emit(chunk)
        except (ProviderUnavailable, ModelNotFound, ProviderError) as exc:
            log.warning("GenerateWorker provider error: %s", exc)
            self.error.emit(str(exc))
        except Exception as exc:
            log.exception("GenerateWorker unexpected error")
            self.error.emit(f"Unexpected error: {exc}")
        finally:
            gen.close()          # explicitly close → triggers httpx context-manager cleanup
            self.finished.emit()


# ---------------------------------------------------------------------------
# Chat panel widget
# ---------------------------------------------------------------------------

class ChatPanel(QWidget):
    """
    Full chat interface embedded as the main window's central widget.

    The panel owns a Conversation (sliding history) and an AIProvider,
    and manages the entire lifecycle of _GenerateWorker instances.
    """

    def __init__(
        self,
        provider: AIProvider,
        conversation: Conversation,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._provider = provider
        self._conversation = conversation
        self._worker: _GenerateWorker | None = None
        self._assistant_buffer: str = ""   # accumulates chunks for history

        self._setup_ui()

    # ------------------------------------------------------------------
    # Public API (called by MainWindow)
    # ------------------------------------------------------------------

    def stop_worker(self) -> None:
        """Stop any in-progress generation. Called by MainWindow.closeEvent()."""
        if self._worker is not None and self._worker.isRunning():
            log.debug("ChatPanel: stopping worker on window close")
            self._worker.stop()
        self._worker = None

    def add_error_message(self, message: str) -> None:
        """Display a styled error line in the chat (called externally, e.g. from MainWindow)."""
        escaped = html.escape(message)
        self._display.append(f'<span style="color:#ff6b6b">⚠ {escaped}</span>')

    def add_info_message(self, message: str) -> None:
        """Display a neutral system-info line (e.g. 'Ollama offline' hint on startup)."""
        escaped = html.escape(message)
        self._display.append(f'<span style="color:#888888"><i>{escaped}</i></span>')

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # --- Chat display ---
        self._display = QTextEdit()
        self._display.setReadOnly(True)
        self._display.setStyleSheet(
            "QTextEdit {"
            "  background-color: #1e1e1e;"
            "  color: #dcdcdc;"
            "  font-family: 'Segoe UI', Arial, sans-serif;"
            "  font-size: 13px;"
            "  border: 1px solid #3a3a3a;"
            "  border-radius: 4px;"
            "  padding: 8px;"
            "}"
        )
        layout.addWidget(self._display, stretch=1)

        # --- Input row ---
        input_row = QHBoxLayout()
        input_row.setSpacing(6)

        self._input = QLineEdit()
        self._input.setPlaceholderText("Type a message and press Enter…")
        self._input.setStyleSheet(
            "QLineEdit {"
            "  background-color: #2d2d2d;"
            "  color: #dcdcdc;"
            "  border: 1px solid #3a3a3a;"
            "  border-radius: 4px;"
            "  padding: 6px 10px;"
            "  font-size: 13px;"
            "}"
            "QLineEdit:focus { border-color: #00bfff; }"
        )
        self._input.returnPressed.connect(self._send)

        self._send_btn = QPushButton("Send")
        self._send_btn.setFixedWidth(72)
        self._send_btn.setStyleSheet(
            "QPushButton {"
            "  background-color: #005f8f;"
            "  color: #ffffff;"
            "  border: none;"
            "  border-radius: 4px;"
            "  padding: 6px 12px;"
            "  font-size: 13px;"
            "}"
            "QPushButton:hover  { background-color: #0077b3; }"
            "QPushButton:pressed { background-color: #004d73; }"
            "QPushButton:disabled { background-color: #2d2d2d; color: #555555; }"
        )
        self._send_btn.clicked.connect(self._send)

        input_row.addWidget(self._input)
        input_row.addWidget(self._send_btn)
        layout.addLayout(input_row)

    # ------------------------------------------------------------------
    # Chat display helpers
    # ------------------------------------------------------------------

    def _add_user_message(self, text: str) -> None:
        escaped = html.escape(text)
        self._display.append(f'<b style="color:#aaaaaa">You:</b> {escaped}')

    def _start_assistant_message(self) -> None:
        """Insert the JARVIS label; subsequent chunks stream in after it."""
        self._display.append('<b style="color:#00bfff">JARVIS:</b> ')
        # Reset the char format to plain white so streaming chunks don't
        # inherit the bold blue style from the label above.
        cursor = self._display.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(220, 220, 220))
        fmt.setFontWeight(QFont.Weight.Normal)
        cursor.setCharFormat(fmt)
        self._display.setTextCursor(cursor)
        self._display.ensureCursorVisible()

    def _append_chunk(self, chunk: str) -> None:
        """Append a streamed text chunk at the cursor — no new paragraph."""
        cursor = self._display.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        # Reaffirm plain format on every chunk to be safe
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(220, 220, 220))
        fmt.setFontWeight(QFont.Weight.Normal)
        cursor.setCharFormat(fmt)
        cursor.insertText(chunk)
        self._display.setTextCursor(cursor)
        self._display.ensureCursorVisible()

    # ------------------------------------------------------------------
    # Send / worker lifecycle
    # ------------------------------------------------------------------

    def _send(self) -> None:
        text = self._input.text().strip()
        if not text or self._worker is not None:
            return

        self._input.clear()
        self._conversation.add_user(text)
        self._add_user_message(text)
        self._start_assistant_message()
        self._assistant_buffer = ""

        self._set_generating(True)
        messages = self._conversation.messages()

        self._worker = _GenerateWorker(self._provider, messages, parent=self)
        self._worker.chunk_ready.connect(self._on_chunk)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()
        log.debug("ChatPanel: generation worker started")

    def _set_generating(self, generating: bool) -> None:
        self._send_btn.setEnabled(not generating)
        self._input.setEnabled(not generating)
        if not generating:
            self._input.setFocus()

    # ------------------------------------------------------------------
    # Worker signal handlers (always called on the main thread by Qt)
    # ------------------------------------------------------------------

    def _on_chunk(self, chunk: str) -> None:
        self._assistant_buffer += chunk
        self._append_chunk(chunk)

    def _on_error(self, message: str) -> None:
        log.warning("ChatPanel: generation error: %s", message)
        self.add_error_message(message)

    def _on_finished(self) -> None:
        log.debug("ChatPanel: generation finished")
        if self._assistant_buffer:
            self._conversation.add_assistant(self._assistant_buffer)
        self._assistant_buffer = ""
        self._set_generating(False)
        if self._worker is not None:
            self._worker.deleteLater()   # safe Qt cleanup via event loop
            self._worker = None
