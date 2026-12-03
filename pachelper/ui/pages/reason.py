"""Marcar o motivo da instalação (-D)."""

from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLineEdit

from ...pacman import ValidationError, set_reason
from .base import Page


class ReasonPage(Page):
    def __init__(self, controller) -> None:
        super().__init__(controller)

        self.add_header(
            "Motivo da instalação",
            "Diga ao pacman se um pacote foi instalado por você ou veio como dependência (-D).",
        )

        form = self.add_form()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Ex.: python-requests")
        form.addRow("Pacote:", self.input)

        self.mode = QComboBox()
        self.mode.addItem("Dependência (--asdeps) — pode virar órfão", True)
        self.mode.addItem("Instalado por mim (--asexplicit) — protegido da limpeza", False)
        form.addRow("Marcar como:", self.mode)

        apply_button = self.button("Aplicar", primary=True, slot=self._apply)
        row = QHBoxLayout()
        row.addWidget(apply_button)
        row.addStretch(1)
        self.content_layout.addLayout(row)

        self.add_note(
            "Marque como explícito antes de rodar a limpeza de órfãos se quiser preservar o pacote."
        )
        self.add_stretch()

    def _apply(self) -> None:
        try:
            command = set_reason(
                self.input.text(), as_dependency=bool(self.mode.currentData())
            )
        except ValidationError as exc:
            self.controller.set_status(str(exc), "warning")
            return
        self.controller.execute(command)
