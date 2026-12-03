"""Instalar um arquivo local ou de uma URL baixada (-U)."""

from __future__ import annotations

from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLineEdit

from ...pacman import ValidationError, install_local
from .base import Page


class LocalFilePage(Page):
    def __init__(self, controller) -> None:
        super().__init__(controller)

        self.add_header(
            "Arquivo local",
            "Instale um pacote .pkg.tar.zst já baixado (-U). Também serve para downgrade.",
        )

        form = self.add_form()
        self.path = QLineEdit()
        self.path.setPlaceholderText("Ex.: ~/Downloads/pacote-1.0-1-x86_64.pkg.tar.zst")
        browse = self.button("Escolher arquivo…", slot=self._browse)
        path_row = QHBoxLayout()
        path_row.setSpacing(8)
        path_row.addWidget(self.path, 1)
        path_row.addWidget(browse)
        form.addRow("Arquivo:", path_row)

        install_button = self.button("Instalar arquivo", primary=True, slot=self._install)
        row = QHBoxLayout()
        row.addWidget(install_button)
        row.addStretch(1)
        self.content_layout.addLayout(row)

        self.add_note(
            "Para fazer downgrade, selecione uma versão antiga que ainda esteja no cache "
            "em /var/cache/pacman/pkg/."
        )
        self.add_stretch()

    def _browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Escolher pacote",
            "",
            "Pacotes do pacman (*.pkg.tar.zst *.pkg.tar.xz *.pkg.tar.gz);;Todos os arquivos (*)",
        )
        if path:
            self.path.setText(path)

    def _install(self) -> None:
        try:
            command = install_local(self.path.text())
        except ValidationError as exc:
            self.controller.set_status(str(exc), "warning")
            return
        self.controller.execute(command)
