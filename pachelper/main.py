"""Ponto de entrada: python3 -m pachelper."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QIcon, QPalette
from PySide6.QtWidgets import QApplication

from .ui.main_window import MainWindow


def _load_icon() -> QIcon:
    """Prefere o ícone instalado no tema; usa o SVG do projeto como reserva."""
    icon = QIcon.fromTheme("pachelper")
    if not icon.isNull():
        return icon
    path = Path(__file__).resolve().parent.parent / "assets" / "pachelper.svg"
    return QIcon(str(path)) if path.exists() else QIcon()


def _build_style(app: QApplication) -> str:
    palette = app.palette()
    dark = palette.color(QPalette.ColorRole.Window).lightness() < 128
    if dark:
        background = palette.color(QPalette.ColorRole.Button).name()
        text = palette.color(QPalette.ColorRole.BrightText).name()
        accent = palette.color(QPalette.ColorRole.Highlight).name()
        selected = (
            "QListWidget#sidebar::item:selected {"
            f" background: {background};"
            f" color: {text};"
            f" border-left: 3px solid {accent};"
            " padding-left: 5px;"
            " }"
        )
    else:
        background = palette.color(QPalette.ColorRole.Highlight).name()
        text = palette.color(QPalette.ColorRole.HighlightedText).name()
        selected = (
            "QListWidget#sidebar::item:selected {"
            f" background: {background};"
            f" color: {text};"
            " }"
        )

    return f"""
QLabel#pageTitle {{ font-size: 20px; font-weight: 600; }}
QPushButton[primary="true"] {{ font-weight: 600; padding: 5px 14px; }}
QListWidget#sidebar {{ border: none; background: transparent; }}
QListWidget#sidebar::item {{ padding: 7px 8px; border-radius: 6px; }}
QListWidget#sidebar::item:hover {{ background: palette(button); }}
{selected}
"""


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("PacHelper")
    app.setApplicationDisplayName("PacHelper")
    app.setDesktopFileName("pachelper")

    app.setWindowIcon(_load_icon())
    app.setStyleSheet(_build_style(app))

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
