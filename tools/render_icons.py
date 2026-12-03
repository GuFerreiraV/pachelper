"""Gera os PNGs do ícone a partir do SVG para o tema hicolor."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QGuiApplication, QIcon

SIZES = (16, 22, 24, 32, 48, 64, 128, 256)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    source = root / "assets" / "pachelper.svg"
    output = root / "assets" / "icons"
    output.mkdir(parents=True, exist_ok=True)

    app = QGuiApplication(sys.argv)  # noqa: F841 - necessário para QIcon
    icon = QIcon(str(source))
    if icon.isNull():
        print(f"ícone inválido: {source}", file=sys.stderr)
        return 1

    for size in SIZES:
        pixmap = icon.pixmap(size, size)
        if pixmap.isNull():
            print(f"falha ao renderizar {size}x{size}", file=sys.stderr)
            return 1
        path = output / f"pachelper-{size}.png"
        if not pixmap.save(str(path), "PNG"):
            print(f"falha ao salvar {path}", file=sys.stderr)
            return 1

    print(f"{len(SIZES)} PNGs gerados em {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
