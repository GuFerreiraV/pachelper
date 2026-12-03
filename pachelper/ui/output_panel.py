"""Painel inferior com a prévia do comando e a saída em tempo real."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor, QFontDatabase, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

_ERROR = "#e01b24"
_SUCCESS = "#2ec27e"
_WARNING = "#f5a623"


class OutputPanel(QWidget):
    cancel_requested = Signal()
    clear_requested = Signal()
    history_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.preview = QLineEdit()
        self.preview.setReadOnly(True)
        self.preview.setPlaceholderText("Nenhum comando executado ainda.")
        self.preview.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))

        self.status = QLabel("Pronto.")
        self.status.setWordWrap(True)

        self.history_button = QPushButton("Histórico")
        self.history_button.setToolTip("Comandos executados nesta sessão")
        self.history_button.clicked.connect(self.history_requested)

        self.clear_button = QPushButton("Limpar")
        self.clear_button.clicked.connect(self.clear_requested)

        self.cancel_button = QPushButton("Cancelar")
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_requested)

        header = QHBoxLayout()
        header.setSpacing(8)
        label = QLabel("Comando:")
        label.setStyleSheet("font-weight: 600;")
        header.addWidget(label)
        header.addWidget(self.preview, 1)
        header.addWidget(self.history_button)
        header.addWidget(self.clear_button)
        header.addWidget(self.cancel_button)

        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setMaximumBlockCount(20000)
        self.console.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        console_font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        console_font.setPointSize(10)
        self.console.setFont(console_font)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(6)
        layout.addLayout(header)
        layout.addWidget(self.status)
        layout.addWidget(self.console, 1)

    # -- estado --------------------------------------------------------

    def set_running(self, running: bool) -> None:
        self.cancel_button.setEnabled(running)

    def set_status(self, text: str, level: str = "info") -> None:
        colors = {"error": _ERROR, "success": _SUCCESS, "warning": _WARNING}
        color = colors.get(level)
        self.status.setText(text)
        self.status.setStyleSheet(f"color: {color};" if color else "")

    def show_command(self, text: str) -> None:
        self.preview.setText(text)
        self.preview.setCursorPosition(0)

    def clear(self) -> None:
        self.console.clear()

    # -- saída ---------------------------------------------------------

    def append(self, text: str, error: bool = False) -> None:
        if not text:
            return
        scrollbar = self.console.verticalScrollBar()
        at_bottom = scrollbar.value() >= scrollbar.maximum() - 4

        cursor = self.console.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        if error:
            fmt.setForeground(QColor(_ERROR))
        cursor.setCharFormat(fmt)
        cursor.insertText(text)

        if at_bottom:
            scrollbar.setValue(scrollbar.maximum())

    def append_line(self, text: str, error: bool = False) -> None:
        self.append(text + "\n", error=error)
