# PacHelper

Interface gráfica simples para os comandos do `pacman` que uso no dia a dia no CachyOS/Arch.
O guia que originou o projeto está em [`pacman-comandos.md`](pacman-comandos.md).

![alt text](image.png)

## O que faz

- **Buscar** pacotes nos repositórios (`-Ss`) com botão para instalar direto.
- **Instalar/atualizar** (`-S`, `-Syu`, `-Syyu`, `--needed`).
- **Remover** (`-R`, `-Rs`, `-Rns`, `-Rdd`).
- **Consultar** (`-Q`, `-Qs`, `-Qi`, `-Ql`, `-Qo`, `-Qe`, `-Qm`, `-Qdt`, `-Qu`, `-Qk`, `-Si`, `-Sg`).
- **Limpar** órfãos, cache (`-Sc`, `-Scc`) e `paccache`.
- **Instalar arquivo local** (`-U`), inclusive downgrade pelo cache.
- **Fornecedor de arquivo** (`-Fy`, `-F`).
- **Marcar motivo da instalação** (`-D --asdeps/--asexplicit`).

Antes de executar qualquer operação de escrita, o app mostra a prévia exata do comando e pede
confirmação. A autenticação de root é feita pelo **polkit** (`pkexec`), então nenhuma senha passa
pelo aplicativo.

## Requisitos

- CachyOS/Arch com `pacman`, `pacman-contrib` (`paccache`), `pkexec` e um agente polkit (KDE).
- Python 3 com PySide6 (Qt6). No CachyOS: `sudo pacman -S python-pyside6`.

## Como usar

```bash
./run.sh
```

Ou instale o atalho no menu de aplicativos:

```bash
./install.sh
```

Depois procure por **PacHelper** no menu do KDE.

Se o menu já estava aberto durante a instalação, saia e entre na sessão (ou
reinicie o `plasmashell`) para o KDE recarregar o ícone.

## Testes

```bash
python3 -m unittest discover -s tests -v
```

## Estrutura

```
pachelper/
├── main.py          # aplicação Qt
├── pacman.py        # montagem/validação dos comandos e parsers
├── runner.py        # QProcess, pkexec, cancelamento e fallback
├── supervisor.py    # cria o grupo de processos antes do exec
└── ui/              # janela, painel de saída e páginas

assets/              # ícone SVG/PNGs e modelo do atalho .desktop
tools/render_icons.py  # gera os PNGs do ícone a partir do SVG
```

O design completo está em [`docs/design/2026-11-26-pachelper.md`](docs/design/2026-11-26-pachelper.md).

## Licença

[MIT](LICENSE).
