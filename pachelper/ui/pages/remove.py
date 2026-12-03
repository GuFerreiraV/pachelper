"""Remover pacotes (-R)."""

from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLineEdit

from ...pacman import ValidationError, remove
from .base import Page

_MODES = (
    ("-R   só o pacote", "R"),
    ("-Rs  pacote + dependências que ninguém usa", "Rs"),
    ("-Rns pacote + dependências + arquivos de configuração (recomendado)", "Rns"),
    ("-Rdd ignorar dependências (perigoso)", "Rdd"),
)


class RemovePage(Page):
    def __init__(self, controller) -> None:
        super().__init__(controller)

        self.add_header(
            "Remover",
            "Desinstale pacotes. O modo padrão (-Rns) também limpa dependências e configurações.",
        )

        form = self.add_form()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Ex.: firefox")
        form.addRow("Pacote:", self.input)

        self.mode = QComboBox()
        for label, value in _MODES:
            self.mode.addItem(label, value)
        self.mode.setCurrentIndex(2)
        form.addRow("Modo:", self.mode)

        remove_button = self.button("Remover", primary=True, slot=self._remove)
        row = QHBoxLayout()
        row.addWidget(remove_button)
        row.addStretch(1)
        self.content_layout.addLayout(row)

        self.add_note(
            "O modo -Rdd só deve ser usado quando você sabe exatamente o que está fazendo."
        )
        self.add_stretch()

    def _remove(self) -> None:
        try:
            command = remove(self.input.text(), self.mode.currentData())
        except ValidationError as exc:
            self.controller.set_status(str(exc), "warning")
            return
        self.controller.execute(command)
