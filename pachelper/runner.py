"""Executa comandos do pacman com saída em tempo real e cancelamento."""

from __future__ import annotations

import os
import shutil
import signal
import sys
from pathlib import Path

from PySide6.QtCore import QElapsedTimer, QObject, QProcess, QTimer, Signal

from .pacman import Command

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


class CommandRunner(QObject):
    output = Signal(str, bool)      # texto, é_stderr
    started = Signal(str)           # comando exibido
    finished = Signal(int, float)   # código de saída, segundos
    capture_done = Signal(int, str, str)  # código, stdout, stderr
    failed = Signal(str)            # erro ao iniciar o processo

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._proc: QProcess | None = None
        self._mode = "stream"
        self._stdout = bytearray()
        self._stderr = bytearray()
        self._timer = QElapsedTimer()
        self._cancel_timer = QTimer(self)
        self._cancel_timer.setSingleShot(True)
        self._cancel_timer.timeout.connect(self._force_kill)

    @property
    def busy(self) -> bool:
        return self._proc is not None

    # -- API -----------------------------------------------------------

    def run(self, command: Command) -> bool:
        return self._start(command, "stream")

    def capture(self, command: Command) -> bool:
        return self._start(command, "capture")

    def cancel(self) -> None:
        proc = self._proc
        if proc is None:
            return
        pid = proc.processId()
        if pid > 0:
            try:
                os.killpg(pid, signal.SIGTERM)
            except ProcessLookupError:
                proc.terminate()
            except PermissionError:
                proc.terminate()
        else:
            proc.terminate()
        self._cancel_timer.start(5000)

    # -- interno -------------------------------------------------------

    def _start(self, command: Command, mode: str) -> bool:
        if self._proc is not None:
            return False

        argv = list(command.argv)
        argv[0] = shutil.which(argv[0]) or argv[0]
        if command.needs_root:
            argv = ["pkexec", *argv]

        proc = QProcess(self)
        proc.setProgram(sys.executable)
        proc.setArguments(["-m", "pachelper.supervisor", *argv])
        proc.setWorkingDirectory(str(_PROJECT_ROOT))
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)
        proc.setStandardInputFile("/dev/null")
        proc.readyReadStandardOutput.connect(self._read_stdout)
        proc.readyReadStandardError.connect(self._read_stderr)
        proc.finished.connect(self._on_finished)
        proc.errorOccurred.connect(self._on_error)

        self._proc = proc
        self._mode = mode
        self._stdout.clear()
        self._stderr.clear()
        self._cancel_timer.stop()
        self._timer.start()
        if mode == "stream":
            self.started.emit(command.display())
        proc.start()
        return True

    def _read_stdout(self) -> None:
        proc = self._proc
        if proc is None:
            return
        data = bytes(proc.readAllStandardOutput())
        if not data:
            return
        if self._mode == "capture":
            self._stdout.extend(data)
        else:
            self.output.emit(data.decode("utf-8", "replace"), False)

    def _read_stderr(self) -> None:
        proc = self._proc
        if proc is None:
            return
        data = bytes(proc.readAllStandardError())
        if not data:
            return
        if self._mode == "capture":
            self._stderr.extend(data)
        else:
            self.output.emit(data.decode("utf-8", "replace"), True)

    def _on_finished(self, code: int, status: QProcess.ExitStatus) -> None:
        proc = self._proc
        if proc is None:
            return
        # Aproveita o que ainda estiver no buffer.
        self._read_stdout()
        self._read_stderr()

        self._cancel_timer.stop()
        self._proc = None
        if status == QProcess.ExitStatus.CrashExit:
            code = -1
        elapsed = self._timer.elapsed() / 1000.0

        if self._mode == "capture":
            stdout = self._stdout.decode("utf-8", "replace")
            stderr = self._stderr.decode("utf-8", "replace")
            self._stdout.clear()
            self._stderr.clear()
            proc.deleteLater()
            self.capture_done.emit(code, stdout, stderr)
        else:
            proc.deleteLater()
            self.finished.emit(code, elapsed)

    def _on_error(self, error: QProcess.ProcessError) -> None:
        if error != QProcess.ProcessError.FailedToStart:
            return
        proc = self._proc
        self._proc = None
        self._cancel_timer.stop()
        if proc is not None:
            proc.deleteLater()
        self.failed.emit("Não foi possível iniciar o processo.")

    def _force_kill(self) -> None:
        proc = self._proc
        if proc is None:
            return
        pid = proc.processId()
        if pid > 0:
            try:
                os.killpg(pid, signal.SIGKILL)
                return
            except (ProcessLookupError, PermissionError):
                pass
        proc.kill()
