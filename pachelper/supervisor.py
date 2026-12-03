"""Cria um novo grupo de processos e executa o comando recebido.

Usado pelo runner para que o cancelamento atinja o pkexec e o pacman.
"""

from __future__ import annotations

import os
import sys


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("uso: python -m pachelper.supervisor COMANDO [ARGS...]")
    try:
        os.setsid()
    except OSError:
        # Já somos líderes de grupo; segue em frente.
        pass
    os.execvp(sys.argv[1], sys.argv[1:])


if __name__ == "__main__":
    main()
