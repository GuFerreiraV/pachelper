"""Consultas (-Q, -Qi, -Ql, -Qo, -Qu, -F etc.)."""

from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QLineEdit

from ...pacman import QUERIES, ValidationError, query
from .base import Page


class QueryPage(Page):
    def __init__(self, controller) -> None:
        super().__init__(controller)

        self.add_header(
            "Consultar",
            "Consulte pacotes instalados, arquivos, órfãos e atualizações disponíveis.",
        )

        form = self.add_form()
        self.combo = QComboBox()
        for spec in QUERIES:
            self.combo.addItem(spec.label, spec.id)
        form.addRow("Consulta:", self.combo)

        self.argument = QLineEdit()
        self.browse = self.button("Escolher arquivo…", slot=self._browse)
        self.browse.setVisible(False)
        argument_row = QHBoxLayout()
        argument_row.setSpacing(8)
        argument_row.addWidget(self.argument, 1)
        argument_row.addWidget(self.browse)
        form.addRow("Argumento:", argument_row)

        run_button = self.button("Executar consulta", primary=True, slot=self._run)
        row = QHBoxLayout()
        row.addWidget(run_button)
        row.addStretch(1)
        self.content_layout.addLayout(row)

        self.add_note(
            "A saída aparece no painel inferior. Consultas não pedem confirmação e não alteram o sistema."
        )
        self.add_stretch()

        self.combo.currentIndexChanged.connect(self._sync_spec)
        self._sync_spec()

    def _sync_spec(self) -> None:
        spec = QUERIES[self.combo.currentIndex()]
        has_argument = spec.argument_kind is not None
        self.argument.setEnabled(has_argument)
        self.argument.setPlaceholderText(spec.argument or "Sem argumento")
        if not has_argument:
            self.argument.clear()
        self.browse.setVisible(spec.argument_kind == "path")

    def _browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Escolher arquivo", "/usr/bin")
        if path:
            self.argument.setText(path)

    def _run(self) -> None:
        spec = QUERIES[self.combo.currentIndex()]
        try:
            command = query(spec.id, self.argument.text())
        except ValidationError as exc:
            self.controller.set_status(str(exc), "warning")
            return
        self.controller.execute(command)
