"""Busca interativa nos repositórios (-Ss)."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
)

from ...pacman import ValidationError, parse_search, parse_term, search
from .base import Page


class SearchPage(Page):
    def __init__(self, controller) -> None:
        super().__init__(controller)
        self._last_term: str | None = None
        self._dirty = False

        self.add_header(
            "Buscar",
            "Pesquise nos repositórios oficiais por nome ou descrição (-Ss).",
        )

        self.input = QLineEdit()
        self.input.setPlaceholderText("Ex.: docker, editor de texto, neovim")
        self.input.returnPressed.connect(self.search)
        search_button = self.button("Buscar", primary=True, slot=self.search)

        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(self.input, 1)
        row.addWidget(search_button)
        self.content_layout.addLayout(row)

        self.result_label = QLabel("Digite um termo para buscar.")
        self.content_layout.addWidget(self.result_label)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Pacote", "Versão", "Descrição"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._update_install_button)
        self.table.cellDoubleClicked.connect(lambda *_: self._install_selected())
        self.content_layout.addWidget(self.table, 1)

        self.install_button = self.button(
            "Instalar selecionado", primary=True, slot=self._install_selected
        )
        self.install_button.setEnabled(False)
        self.content_layout.addWidget(self.install_button)

        self.controller.system_changed.connect(self._on_system_changed)

    # -- atualização automática ----------------------------------------

    def _on_system_changed(self) -> None:
        self._dirty = True
        if self.isVisible():
            self._maybe_refresh()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 - API do Qt
        super().showEvent(event)
        self._maybe_refresh()

    def _maybe_refresh(self) -> None:
        if self._dirty and self._last_term and not self.controller.runner.busy:
            self._dirty = False
            self._run_search(self._last_term)

    # -- ações ---------------------------------------------------------

    def search(self) -> None:
        try:
            term = parse_term(self.input.text(), "termo de busca")
        except ValidationError as exc:
            self.controller.set_status(str(exc), "warning")
            return
        self._last_term = term
        self._run_search(term)

    def _run_search(self, term: str) -> None:
        self.controller.capture(
            search(term),
            self._on_results,
            f"Buscando “{term}”…",
        )

    def _on_results(self, code: int, stdout: str, stderr: str) -> None:
        if code != 0 and not stdout.strip():
            self.table.setRowCount(0)
            if stderr.strip():
                message = stderr.strip().splitlines()[-1]
                self.result_label.setText("A busca falhou.")
                self.controller.set_status(f"Busca falhou: {message}", "error")
            else:
                self.result_label.setText("Nenhum pacote encontrado.")
                self.controller.set_status("Nenhum pacote encontrado.", "info")
            return

        results = parse_search(stdout)
        self.table.setRowCount(len(results))
        for row, result in enumerate(results):
            name_item = QTableWidgetItem(result.name)
            name_item.setData(
                Qt.ItemDataRole.UserRole, f"{result.repo}/{result.name}"
            )
            name_item.setToolTip(f"{result.repo}/{result.name}")
            version_item = QTableWidgetItem(result.version)
            description = result.description
            if result.installed:
                description = "[instalado] " + description
            description_item = QTableWidgetItem(description)
            description_item.setToolTip(description)
            self.table.setItem(row, 0, name_item)
            self.table.setItem(row, 1, version_item)
            self.table.setItem(row, 2, description_item)

        self.table.clearSelection()
        if results:
            self.result_label.setText(f"{len(results)} pacote(s) encontrado(s).")
            self.controller.set_status("Busca concluída.", "success")
        else:
            self.result_label.setText("Nenhum pacote encontrado.")
            self.controller.set_status("Nenhum pacote encontrado.", "info")
        self._update_install_button()

    def _selected_name(self) -> str | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        if item is None:
            return None
        return item.data(Qt.ItemDataRole.UserRole)

    def _update_install_button(self) -> None:
        self.install_button.setEnabled(
            self._selected_name() is not None and not self.controller.runner.busy
        )

    def _install_selected(self) -> None:
        name = self._selected_name()
        if not name:
            return
        install_page = self.controller.pages["install"]
        self.controller.navigate("install")
        install_page.set_packages([name])

    def set_busy(self, busy: bool) -> None:
        super().set_busy(busy)
        if not busy:
            self._update_install_button()
