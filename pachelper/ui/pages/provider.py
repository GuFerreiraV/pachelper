"""Descobrir qual pacote fornece um arquivo (-F)."""

from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QLineEdit

from ...pacman import ValidationError, file_db_update, file_search
from .base import Page


class ProviderPage(Page):
    def __init__(self, controller) -> None:
        super().__init__(controller)

        self.add_header(
            "Fornecedor de arquivo",
            "Descubra qual pacote fornece um arquivo, inclusive pacotes ainda não instalados (-F).",
        )

        update_button = self.button(
            "Atualizar banco de arquivos (-Fy)", slot=self._update_db
        )
        row = QHBoxLayout()
        row.addWidget(update_button)
        row.addStretch(1)
        self.content_layout.addLayout(row)

        form = self.add_form()
        self.term = QLineEdit()
        self.term.setPlaceholderText("Ex.: ifconfig, /usr/bin/python")
        self.term.returnPressed.connect(self._search)
        search_button = self.button("Procurar (-F)", primary=True, slot=self._search)
        term_row = QHBoxLayout()
        term_row.setSpacing(8)
        term_row.addWidget(self.term, 1)
        term_row.addWidget(search_button)
        form.addRow("Arquivo:", term_row)

        self.add_note(
            "Rode a atualização do banco uma vez (e após grandes atualizações) antes de procurar. "
            "A busca exata aceita o caminho completo, por exemplo /usr/bin/ifconfig."
        )
        self.add_stretch()

    def _update_db(self) -> None:
        self.controller.execute(file_db_update())

    def _search(self) -> None:
        try:
            command = file_search(self.term.text())
        except ValidationError as exc:
            self.controller.set_status(str(exc), "warning")
            return
        self.controller.execute(command)
