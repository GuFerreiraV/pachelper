"""Limpeza de órfãos e do cache."""

from __future__ import annotations

from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QSpinBox,
    QVBoxLayout,
)

from ...pacman import (
    ValidationError,
    clean_cache,
    orphan_removal,
    orphans_query,
    paccache,
    parse_orphans,
)
from .base import Page


class CleanPage(Page):
    def __init__(self, controller) -> None:
        super().__init__(controller)
        self._loaded_orphans = False
        self._dirty = False

        self.add_header(
            "Limpar",
            "Remova dependências órfãs e versões antigas do cache de pacotes.",
        )

        orphans_box = QGroupBox("Pacotes órfãos")
        orphans_layout = QVBoxLayout(orphans_box)
        orphans_layout.setSpacing(8)
        orphans_layout.addWidget(
            QLabel("Dependências que nenhum pacote instalado usa mais.")
        )
        self.orphan_list = QListWidget()
        self.orphan_list.setMaximumHeight(110)
        orphans_layout.addWidget(self.orphan_list)
        orphan_buttons = QHBoxLayout()
        self.list_button = self.button("Listar órfãos", slot=self.list_orphans)
        self.remove_button = self.button(
            "Remover órfãos", primary=True, slot=self._remove_orphans
        )
        self.remove_button.setEnabled(False)
        orphan_buttons.addWidget(self.list_button)
        orphan_buttons.addWidget(self.remove_button)
        orphan_buttons.addStretch(1)
        orphans_layout.addLayout(orphan_buttons)
        self.content_layout.addWidget(orphans_box)

        cache_box = QGroupBox("Cache do pacman")
        cache_layout = QVBoxLayout(cache_box)
        cache_layout.setSpacing(8)
        cache_layout.addWidget(QLabel("O cache fica em /var/cache/pacman/pkg/."))
        cache_buttons = QHBoxLayout()
        cache_buttons.addWidget(
            self.button("Limpar cache (-Sc)", slot=self._clean_cache)
        )
        cache_buttons.addWidget(
            self.button("Limpar tudo (-Scc)", slot=self._clean_cache_all)
        )
        cache_buttons.addStretch(1)
        cache_layout.addLayout(cache_buttons)
        self.content_layout.addWidget(cache_box)

        paccache_box = QGroupBox("paccache")
        paccache_layout = QHBoxLayout(paccache_box)
        paccache_layout.addWidget(QLabel("Manter as"))
        self.keep = QSpinBox()
        self.keep.setRange(1, 20)
        self.keep.setValue(2)
        paccache_layout.addWidget(self.keep)
        paccache_layout.addWidget(QLabel("últimas versões de cada pacote"))
        paccache_layout.addStretch(1)
        paccache_layout.addWidget(
            self.button("Executar paccache", primary=True, slot=self._paccache)
        )
        self.content_layout.addWidget(paccache_box)

        self.add_note(
            "O -Scc apaga todo o cache, inclusive as versões que permitiriam um downgrade."
        )
        self.add_stretch()

        self.controller.system_changed.connect(self._on_system_changed)

    # -- órfãos --------------------------------------------------------

    def list_orphans(self) -> None:
        self._loaded_orphans = True
        self.controller.capture(
            orphans_query(), self._on_orphans, "Procurando pacotes órfãos…"
        )

    def _on_orphans(self, code: int, stdout: str, stderr: str) -> None:
        names = parse_orphans(stdout)
        self.orphan_list.clear()
        self.orphan_list.addItems(names)
        if code != 0 and stderr.strip() and not names:
            self.controller.set_status(
                f"Falha ao listar órfãos: {stderr.strip().splitlines()[-1]}", "error"
            )
        elif names:
            self.controller.set_status(f"{len(names)} pacote(s) órfão(s).", "info")
        else:
            self.controller.set_status("Nenhum pacote órfão.", "success")
        self._sync_remove_button()

    def _remove_orphans(self) -> None:
        names = [self.orphan_list.item(i).text() for i in range(self.orphan_list.count())]
        try:
            command = orphan_removal(names)
        except ValidationError as exc:
            self.controller.set_status(str(exc), "warning")
            return
        self.controller.execute(command)

    def _on_system_changed(self) -> None:
        self._dirty = True
        if self.isVisible():
            self._maybe_refresh()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 - API do Qt
        super().showEvent(event)
        self._maybe_refresh()

    def _maybe_refresh(self) -> None:
        if self._dirty and self._loaded_orphans and not self.controller.runner.busy:
            self._dirty = False
            self.list_orphans()

    # -- cache ---------------------------------------------------------

    def _clean_cache(self) -> None:
        self.controller.execute(clean_cache())

    def _clean_cache_all(self) -> None:
        self.controller.execute(clean_cache(all_versions=True))

    def _paccache(self) -> None:
        try:
            command = paccache(self.keep.value())
        except ValidationError as exc:
            self.controller.set_status(str(exc), "warning")
            return
        self.controller.execute(command)

    # -- estado --------------------------------------------------------

    def _sync_remove_button(self) -> None:
        self.remove_button.setEnabled(
            self.orphan_list.count() > 0 and not self.controller.runner.busy
        )

    def set_busy(self, busy: bool) -> None:
        super().set_busy(busy)
        if not busy:
            self._sync_remove_button()
