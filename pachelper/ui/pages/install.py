"""Instalar pacotes e atualizar o sistema (-S)."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QVBoxLayout,
)

from ...pacman import ValidationError, install, update_system
from .base import Page


class InstallPage(Page):
    def __init__(self, controller) -> None:
        super().__init__(controller)

        self.add_header(
            "Instalar / atualizar",
            "Instale pacotes dos repositórios oficiais e mantenha o sistema em dia.",
        )

        form = self.add_form()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Ex.: git neovim htop")
        form.addRow("Pacotes:", self.input)

        self.needed = QCheckBox("Pular pacotes que já estão atualizados (--needed)")
        self.update_first = QCheckBox("Atualizar o sistema antes de instalar (-Syu)")
        self.content_layout.addWidget(self.needed)
        self.content_layout.addWidget(self.update_first)

        install_button = self.button("Instalar pacotes", primary=True, slot=self._install)
        row = QHBoxLayout()
        row.addWidget(install_button)
        row.addStretch(1)
        self.content_layout.addLayout(row)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        self.content_layout.addWidget(separator)

        system_box = QGroupBox("Sistema")
        system_layout = QVBoxLayout(system_box)
        system_layout.setSpacing(8)
        self.force_db = QCheckBox(
            "Baixar novamente a lista de repositórios (-Syyu, use após trocar de mirror)"
        )
        update_button = self.button(
            "Atualizar o sistema (-Syu)", primary=True, slot=self._update
        )
        system_layout.addWidget(self.force_db)
        system_layout.addWidget(update_button)
        self.content_layout.addWidget(system_box)

        self.add_stretch()

    def set_packages(self, names: list[str]) -> None:
        self.input.setText(" ".join(names))
        self.input.setFocus()
        self.input.selectAll()

    def _install(self) -> None:
        try:
            command = install(
                self.input.text(),
                needed=self.needed.isChecked(),
                update_first=self.update_first.isChecked(),
            )
        except ValidationError as exc:
            self.controller.set_status(str(exc), "warning")
            return
        self.controller.execute(command)

    def _update(self) -> None:
        self.controller.execute(update_system(refresh_db=self.force_db.isChecked()))
