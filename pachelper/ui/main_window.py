"""Janela principal: barra lateral, páginas e painel de saída."""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QProcess, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..pacman import Command, Risk, hint_for
from ..runner import CommandRunner
from .output_panel import OutputPanel
from .pages.clean import CleanPage
from .pages.install import InstallPage
from .pages.local_file import LocalFilePage
from .pages.provider import ProviderPage
from .pages.query import QueryPage
from .pages.reason import ReasonPage
from .pages.remove import RemovePage
from .pages.search import SearchPage

_PAGE_DEFS = (
    ("search", "Buscar", "edit-find", SearchPage),
    ("install", "Instalar / atualizar", "system-software-install", InstallPage),
    ("remove", "Remover", "edit-delete", RemovePage),
    ("query", "Consultar", "view-list-details", QueryPage),
    ("clean", "Limpar", "edit-clear", CleanPage),
    ("local", "Arquivo local", "document-open", LocalFilePage),
    ("provider", "Fornecedor de arquivo", "system-search", ProviderPage),
    ("reason", "Motivo da instalação", "emblem-important", ReasonPage),
)


def _fixed_icon(name: str, size: int = 20) -> QIcon:
    """Usa sempre a variante normal do ícone, mesmo com o item selecionado."""
    source = QIcon.fromTheme(name)
    if source.isNull():
        return source

    screen = QApplication.primaryScreen()
    ratio = screen.devicePixelRatio() if screen is not None else 1.0
    pixels = max(1, round(size * ratio))
    pixmap = source.pixmap(
        QSize(pixels, pixels), QIcon.Mode.Normal, QIcon.State.Off
    )
    if pixmap.isNull():
        return source
    pixmap.setDevicePixelRatio(ratio)

    fixed = QIcon()
    for mode in (QIcon.Mode.Normal, QIcon.Mode.Selected, QIcon.Mode.Active):
        fixed.addPixmap(pixmap, mode, QIcon.State.Off)
        fixed.addPixmap(pixmap, mode, QIcon.State.On)
    return fixed


class MainWindow(QMainWindow):
    system_changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PacHelper")
        self.resize(1040, 740)
        self.setMinimumSize(860, 600)

        self.runner = CommandRunner(self)
        self._buffer: list[str] = []
        self._current_command: Command | None = None
        self._capture_callback: Callable[[int, str, str], None] | None = None
        self._history: list[Command] = []
        self._cancel_requested = False
        self._close_pending = False

        self.pages: dict[str, object] = {}
        self.stack = QStackedWidget()
        for key, _label, _icon, page_class in _PAGE_DEFS:
            page = page_class(self)
            self.pages[key] = page
            self.stack.addWidget(page)

        self.sidebar = QListWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setMinimumWidth(200)
        self.sidebar.setMaximumWidth(270)
        self.sidebar.setSpacing(2)
        self.sidebar.setIconSize(QSize(20, 20))
        for key, label, icon_name, _page_class in _PAGE_DEFS:
            item = QListWidgetItem(_fixed_icon(icon_name), label)
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.sidebar.addItem(item)

        top = QWidget()
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(8, 8, 8, 0)
        top_layout.setSpacing(8)
        top_layout.addWidget(self.sidebar)
        top_layout.addWidget(self.stack, 1)

        self.output = OutputPanel()

        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(top)
        splitter.addWidget(self.output)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([520, 220])
        self.setCentralWidget(splitter)

        self.sidebar.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.sidebar.setCurrentRow(0)

        self.runner.output.connect(self._on_output)
        self.runner.started.connect(self._on_started)
        self.runner.finished.connect(self._on_finished)
        self.runner.capture_done.connect(self._on_capture_done)
        self.runner.failed.connect(self._on_failed)

        self.output.cancel_requested.connect(self._cancel)
        self.output.clear_requested.connect(self.output.clear)
        self.output.history_requested.connect(self.show_history)

    # -- navegação -----------------------------------------------------

    def navigate(self, key: str) -> None:
        for row in range(self.sidebar.count()):
            if self.sidebar.item(row).data(Qt.ItemDataRole.UserRole) == key:
                self.sidebar.setCurrentRow(row)
                return

    def set_status(self, text: str, level: str = "info") -> None:
        self.output.set_status(text, level)

    # -- execução ------------------------------------------------------

    def execute(self, command: Command) -> bool:
        if self.runner.busy:
            self.output.set_status("Aguarde o comando atual terminar.", "warning")
            return False
        if command.risk != Risk.SAFE and not self._confirm(command):
            return False

        self._buffer.clear()
        self._current_command = command
        self._cancel_requested = False
        self.output.clear()
        self.output.show_command(command.display())
        self.output.append_line(f"$ {command.display()}\n")
        self.output.set_status("Executando…", "info")
        self._history.append(command)
        self._set_busy(True)
        if not self.runner.run(command):
            self._current_command = None
            self._set_busy(False)
            self.output.set_status("Não foi possível iniciar o comando.", "error")
            return False
        return True

    def capture(
        self,
        command: Command,
        callback: Callable[[int, str, str], None],
        status: str = "Consultando…",
    ) -> bool:
        if self.runner.busy:
            self.output.set_status("Aguarde o comando atual terminar.", "warning")
            return False
        self._capture_callback = callback
        self._cancel_requested = False
        self.output.set_status(status, "info")
        self._set_busy(True)
        if not self.runner.capture(command):
            self._capture_callback = None
            self._set_busy(False)
            self.output.set_status("Não foi possível iniciar a consulta.", "error")
            return False
        return True

    def _set_busy(self, busy: bool) -> None:
        for page in self.pages.values():
            page.set_busy(busy)
        self.output.set_running(busy)
        if not busy and self._close_pending:
            QTimer.singleShot(0, self._finish_close)

    def _finish_close(self) -> None:
        self._close_pending = False
        self.close()

    def _cancel(self) -> None:
        if not self.runner.busy:
            return
        self._cancel_requested = True
        self.output.set_status("Cancelando…", "warning")
        self.runner.cancel()

    def _on_started(self, display: str) -> None:
        self.output.show_command(display)
        self.output.set_status("Executando…", "info")

    def _on_output(self, text: str, is_stderr: bool) -> None:
        self._buffer.append(text)
        self.output.append(text, error=is_stderr)

    def _on_finished(self, code: int, seconds: float) -> None:
        command = self._current_command
        self._current_command = None
        was_cancelled = self._cancel_requested
        self._cancel_requested = False
        self._set_busy(False)

        if was_cancelled and code != 0:
            self.output.set_status("Cancelado.", "warning")
            self.output.append_line("\n[comando cancelado pelo usuário]", error=True)
            return

        self.output.append_line(f"\n[código {code} em {seconds:.1f} s]")

        if code == 0:
            self.output.set_status(f"Concluído em {seconds:.1f} s.", "success")
            if command is not None and command.risk != Risk.SAFE:
                self.system_changed.emit()
            return

        if (
            code == 1
            and command is not None
            and command.risk == Risk.SAFE
            and not "".join(self._buffer).strip()
        ):
            self.output.set_status("Nenhum resultado.", "info")
            return

        hint = hint_for("".join(self._buffer))
        self.output.set_status(f"Falhou (código {code}) em {seconds:.1f} s.", "error")
        if hint:
            self.output.append_line(f"\nDica: {hint}", error=True)
        if command is not None and command.needs_root and code in (126, 127):
            self._offer_fallback(command)

    def _on_capture_done(self, code: int, stdout: str, stderr: str) -> None:
        callback = self._capture_callback
        self._capture_callback = None
        was_cancelled = self._cancel_requested
        self._cancel_requested = False
        self._set_busy(False)
        if was_cancelled:
            self.output.set_status("Consulta cancelada.", "warning")
            return
        if callback is None:
            self.output.set_status(
                "Pronto." if code == 0 else f"Falhou (código {code}).",
                "success" if code == 0 else "error",
            )
            return
        try:
            callback(code, stdout, stderr)
        except Exception as exc:  # noqa: BLE001 - evita derrubar a UI
            self.output.set_status(f"Erro ao processar a resposta: {exc}", "error")

    def _on_failed(self, message: str) -> None:
        self._current_command = None
        self._capture_callback = None
        self._set_busy(False)
        self.output.set_status(message, "error")

    def _confirm(self, command: Command) -> bool:
        box = QMessageBox(self)
        box.setWindowTitle("Confirmar comando")
        details = command.display()
        if command.needs_root:
            details += "\n\nA autenticação será pedida pelo sistema (polkit)."

        if command.risk == Risk.DESTRUCTIVE:
            box.setIcon(QMessageBox.Icon.Warning)
            box.setText(
                "Operação destrutiva: "
                + (command.description or "revise o comando antes de continuar")
            )
            details += "\n\nEsta ação não pode ser desfeita com facilidade."
            yes = box.addButton(
                "Executar mesmo assim", QMessageBox.ButtonRole.DestructiveRole
            )
            cancel = box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(cancel)
        else:
            box.setIcon(QMessageBox.Icon.Question)
            box.setText(command.description or "Executar comando?")
            yes = box.addButton("Executar", QMessageBox.ButtonRole.AcceptRole)
            box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
            box.setDefaultButton(yes)

        box.setInformativeText(details)
        box.exec()
        return box.clickedButton() is yes

    def _offer_fallback(self, command: Command) -> None:
        answer = QMessageBox.question(
            self,
            "Autenticação não concluída",
            "O pkexec não conseguiu executar o comando.\n\n"
            "Deseja abri-lo no Konsole para digitar a senha e responder aos prompts?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            QProcess.startDetached(
                "konsole", ["--hold", "-e", "sudo", *command.argv]
            )
        except Exception as exc:  # noqa: BLE001
            self.output.set_status(f"Não foi possível abrir o Konsole: {exc}", "error")

    # -- histórico -----------------------------------------------------

    def show_history(self) -> None:
        if not self._history:
            QMessageBox.information(
                self, "Histórico", "Nenhum comando foi executado nesta sessão."
            )
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Histórico da sessão")
        dialog.resize(780, 420)
        layout = QVBoxLayout(dialog)

        listing = QListWidget()
        for index, command in enumerate(reversed(self._history), start=1):
            item = QListWidgetItem(f"{index}. {command.display()}")
            item.setData(Qt.ItemDataRole.UserRole, command)
            listing.addItem(item)
        layout.addWidget(listing, 1)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        rerun = QPushButton("Executar novamente")
        close = QPushButton("Fechar")
        buttons.addWidget(rerun)
        buttons.addWidget(close)
        layout.addLayout(buttons)

        def run_selected() -> None:
            item = listing.currentItem()
            if item is None:
                return
            command = item.data(Qt.ItemDataRole.UserRole)
            dialog.accept()
            self.execute(command)

        rerun.clicked.connect(run_selected)
        listing.itemDoubleClicked.connect(lambda *_: run_selected())
        close.clicked.connect(dialog.reject)
        dialog.exec()

    # -- janela --------------------------------------------------------

    def closeEvent(self, event) -> None:  # noqa: N802 - API do Qt
        if not self.runner.busy:
            event.accept()
            return
        if self._close_pending:
            event.ignore()
            return
        answer = QMessageBox.question(
            self,
            "Comando em execução",
            "Há um comando em execução. Deseja cancelá-lo e sair?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._close_pending = True
            self._cancel()
        event.ignore()
