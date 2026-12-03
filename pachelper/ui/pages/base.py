"""Base comum das páginas."""

from __future__ import annotations

from typing import Callable

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QFormLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class Page(QWidget):
    def __init__(self, controller, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self._buttons: list[QPushButton] = []

        self.content_layout = QVBoxLayout(self)
        self.content_layout.setContentsMargins(28, 22, 28, 22)
        self.content_layout.setSpacing(12)

    # -- construção ----------------------------------------------------

    def add_header(self, title: str, subtitle: str) -> None:
        title_label = QLabel(title)
        title_label.setObjectName("pageTitle")
        subtitle_label = QLabel(subtitle)
        subtitle_label.setWordWrap(True)
        subtitle_label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        self.content_layout.addWidget(title_label)
        self.content_layout.addWidget(subtitle_label)

    def add_form(self) -> QFormLayout:
        form = QFormLayout()
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(10)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.content_layout.addLayout(form)
        return form

    def add_note(self, text: str) -> QLabel:
        note = QLabel(text)
        note.setWordWrap(True)
        note.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        self.content_layout.addWidget(note)
        return note

    def button(
        self,
        text: str,
        *,
        primary: bool = False,
        slot: Callable[[], None] | None = None,
    ) -> QPushButton:
        button = QPushButton(text)
        if primary:
            button.setProperty("primary", True)
        if slot is not None:
            button.clicked.connect(slot)
        self._buttons.append(button)
        return button

    def add_stretch(self) -> None:
        self.content_layout.addStretch(1)

    # -- estado --------------------------------------------------------

    def set_busy(self, busy: bool) -> None:
        for button in self._buttons:
            button.setEnabled(not busy)
