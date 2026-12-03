"""Montagem, validação e interpretação dos comandos do pacman."""

from __future__ import annotations

import os
import re
import shlex
from dataclasses import dataclass
from enum import Enum

__all__ = [
    "Command",
    "Risk",
    "ValidationError",
    "SearchResult",
    "QuerySpec",
    "QUERIES",
    "install",
    "update_system",
    "search",
    "repo_info",
    "group_info",
    "remove",
    "orphans_query",
    "orphan_removal",
    "clean_cache",
    "paccache",
    "install_local",
    "file_db_update",
    "file_search",
    "set_reason",
    "query",
    "parse_search",
    "parse_orphans",
    "hint_for",
    "parse_packages",
    "parse_package",
    "parse_term",
    "parse_path",
]


class ValidationError(ValueError):
    """Entrada do usuário inválida."""


class Risk(str, Enum):
    SAFE = "safe"
    CAREFUL = "careful"
    DESTRUCTIVE = "destructive"


@dataclass(frozen=True)
class Command:
    argv: tuple[str, ...]
    needs_root: bool = False
    risk: Risk = Risk.SAFE
    description: str = ""

    def display(self) -> str:
        parts = ["sudo", *self.argv] if self.needs_root else list(self.argv)
        return shlex.join(parts)


# ---------------------------------------------------------------------------
# Validação
# ---------------------------------------------------------------------------

_PKG_PART = r"[A-Za-z0-9@._+-]+"
_PACKAGE_RE = re.compile(rf"^{_PKG_PART}(?:/{_PKG_PART})?$")


def parse_packages(text: str, *, what: str = "pacote") -> list[str]:
    parts = text.split()
    if not parts:
        raise ValidationError(f"Informe ao menos um {what}.")
    invalid = [part for part in parts if not _PACKAGE_RE.fullmatch(part)]
    if invalid:
        raise ValidationError("Nome de pacote inválido: " + ", ".join(invalid))
    return parts


def parse_package(text: str, *, what: str = "pacote") -> str:
    packages = parse_packages(text, what=what)
    if len(packages) != 1:
        raise ValidationError(f"Informe apenas um {what}.")
    return packages[0]


def parse_term(text: str, what: str = "termo") -> str:
    term = text.strip()
    if not term:
        raise ValidationError(f"Informe o {what}.")
    if term.startswith("-"):
        raise ValidationError(f"O {what} não pode começar com '-'.")
    return term


def parse_path(text: str, *, what: str = "arquivo", must_be_file: bool = False) -> str:
    raw = text.strip()
    if not raw:
        raise ValidationError(f"Informe o caminho do {what}.")
    path = os.path.abspath(os.path.expanduser(raw))
    if must_be_file:
        if not os.path.isfile(path):
            raise ValidationError(f"Arquivo não encontrado: {raw}")
    elif not os.path.exists(path):
        raise ValidationError(f"Caminho não encontrado: {raw}")
    return path


# ---------------------------------------------------------------------------
# Instalar e atualizar
# ---------------------------------------------------------------------------

def install(text: str, *, needed: bool = False, update_first: bool = False) -> Command:
    packages = parse_packages(text)
    args = ["pacman", "-Syu" if update_first else "-S"]
    if needed:
        args.append("--needed")
    args.append("--noconfirm")
    args.extend(packages)
    return Command(
        tuple(args),
        needs_root=True,
        risk=Risk.CAREFUL,
        description=f"Instalar {len(packages)} pacote(s)",
    )


def update_system(*, refresh_db: bool = False) -> Command:
    flag = "-Syyu" if refresh_db else "-Syu"
    return Command(
        ("pacman", flag, "--noconfirm"),
        needs_root=True,
        risk=Risk.CAREFUL,
        description="Atualizar o sistema",
    )


def search(term: str) -> Command:
    return Command(("pacman", "-Ss", parse_term(term, "termo de busca")), description="Buscar nos repositórios")


def repo_info(text: str) -> Command:
    packages = parse_packages(text)
    return Command(("pacman", "-Si", *packages), description="Detalhes no repositório")


def group_info(group: str) -> Command:
    return Command(("pacman", "-Sg", parse_term(group, "grupo")), description="Pacotes do grupo")


# ---------------------------------------------------------------------------
# Remover e limpar
# ---------------------------------------------------------------------------

_REMOVE_MODES = {"R", "Rs", "Rns", "Rdd"}


def remove(text: str, mode: str = "Rns") -> Command:
    if mode not in _REMOVE_MODES:
        raise ValidationError(f"Modo de remoção inválido: {mode}")
    packages = parse_packages(text)
    risk = Risk.DESTRUCTIVE if mode == "Rdd" else Risk.CAREFUL
    return Command(
        ("pacman", f"-{mode}", "--noconfirm", *packages),
        needs_root=True,
        risk=risk,
        description=f"Remover {len(packages)} pacote(s) (-{mode})",
    )


def orphans_query() -> Command:
    return Command(("pacman", "-Qdtq"), description="Listar pacotes órfãos")


def orphan_removal(packages: list[str]) -> Command:
    if not packages:
        raise ValidationError("Não há órfãos para remover.")
    valid = parse_packages(" ".join(packages))
    return Command(
        ("pacman", "-Rns", "--noconfirm", *valid),
        needs_root=True,
        risk=Risk.CAREFUL,
        description=f"Remover {len(valid)} pacote(s) órfão(s)",
    )


def clean_cache(*, all_versions: bool = False) -> Command:
    flag = "-Scc" if all_versions else "-Sc"
    return Command(
        ("pacman", flag, "--noconfirm"),
        needs_root=True,
        risk=Risk.DESTRUCTIVE if all_versions else Risk.CAREFUL,
        description="Limpar o cache inteiro" if all_versions else "Limpar versões antigas do cache",
    )


def paccache(keep: int = 2) -> Command:
    if not 1 <= keep <= 20:
        raise ValidationError("A quantidade de versões deve ficar entre 1 e 20.")
    return Command(
        ("paccache", f"-rk{keep}"),
        needs_root=True,
        risk=Risk.CAREFUL,
        description=f"Manter as {keep} últimas versões de cada pacote",
    )


# ---------------------------------------------------------------------------
# Arquivo local, fornecedor e motivo
# ---------------------------------------------------------------------------

def install_local(path: str) -> Command:
    resolved = parse_path(path, what="arquivo de pacote", must_be_file=True)
    return Command(
        ("pacman", "-U", "--noconfirm", resolved),
        needs_root=True,
        risk=Risk.CAREFUL,
        description="Instalar pacote local",
    )


def file_db_update() -> Command:
    return Command(
        ("pacman", "-Fy"),
        needs_root=True,
        risk=Risk.CAREFUL,
        description="Atualizar o banco de arquivos",
    )


def file_search(term: str) -> Command:
    return Command(("pacman", "-F", parse_term(term, "termo")), description="Procurar o dono de um arquivo")


def set_reason(text: str, *, as_dependency: bool) -> Command:
    package = parse_package(text)
    flag = "--asdeps" if as_dependency else "--asexplicit"
    return Command(
        ("pacman", "-D", flag, "--noconfirm", package),
        needs_root=True,
        risk=Risk.CAREFUL,
        description="Marcar como dependência" if as_dependency else "Marcar como instalação explícita",
    )


# ---------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class QuerySpec:
    id: str
    label: str
    flag: str
    argument: str | None = None
    argument_kind: str | None = None  # package | path | term | group
    required: bool = False


QUERIES: tuple[QuerySpec, ...] = (
    QuerySpec("all", "Todos os pacotes instalados", "-Q"),
    QuerySpec("installed_search", "Procurar entre os instalados", "-Qs", "termo", "term", True),
    QuerySpec("info", "Detalhes de um pacote instalado", "-Qi", "pacote", "package", False),
    QuerySpec("files", "Arquivos instalados por um pacote", "-Ql", "pacote", "package", True),
    QuerySpec("owner", "A qual pacote pertence um arquivo", "-Qo", "caminho do arquivo", "path", True),
    QuerySpec("explicit", "Instalados explicitamente", "-Qe"),
    QuerySpec("foreign", "Estrangeiros (AUR ou manuais)", "-Qm"),
    QuerySpec("orphans", "Órfãos", "-Qdt"),
    QuerySpec("updates", "Atualizações disponíveis", "-Qu"),
    QuerySpec("check", "Verificar arquivos de um pacote", "-Qk", "pacote", "package", False),
    QuerySpec("repo", "Detalhes no repositório", "-Si", "pacote", "package", True),
    QuerySpec("group", "Pacotes de um grupo", "-Sg", "grupo", "group", True),
)

QUERY_BY_ID = {spec.id: spec for spec in QUERIES}


def query(spec_id: str, argument: str = "") -> Command:
    try:
        spec = QUERY_BY_ID[spec_id]
    except KeyError as exc:
        raise ValidationError(f"Consulta desconhecida: {spec_id}") from exc

    argv = ["pacman", spec.flag]
    raw = argument.strip()
    if spec.argument_kind:
        if raw:
            if spec.argument_kind == "path":
                argv.append(parse_path(raw))
            elif spec.argument_kind == "package":
                argv.extend(parse_packages(raw))
            elif spec.argument_kind == "group":
                argv.append(parse_term(raw, "grupo"))
            else:
                argv.append(parse_term(raw, spec.argument or "termo"))
        elif spec.required:
            raise ValidationError(f"Informe {spec.argument}.")
    return Command(tuple(argv), risk=Risk.SAFE, description=spec.label)


# ---------------------------------------------------------------------------
# Parsers
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SearchResult:
    repo: str
    name: str
    version: str
    description: str
    installed: bool = False


_SEARCH_HEADER = re.compile(r"^(\S+)/(\S+)\s+(\S+)(.*)$")


def parse_search(output: str) -> list[SearchResult]:
    results: list[SearchResult] = []
    current: tuple[str, str, str, str] | None = None
    description: list[str] = []

    def flush() -> None:
        nonlocal current, description
        if current is not None:
            repo, name, version, rest = current
            results.append(
                SearchResult(repo, name, version, " ".join(description), "[installed" in rest)
            )
        current = None
        description = []

    for line in output.splitlines():
        if not line.strip():
            continue
        if line[0].isspace():
            if current is not None:
                description.append(line.strip())
            continue
        match = _SEARCH_HEADER.match(line)
        if match:
            flush()
            current = (match.group(1), match.group(2), match.group(3), match.group(4))
    flush()
    return results


def parse_orphans(output: str) -> list[str]:
    return [line.strip() for line in output.splitlines() if line.strip()]


_HINTS: tuple[tuple[str, str], ...] = (
    (
        "unable to lock database",
        "O banco do pacman está travado: outro pacman ou pamac pode estar rodando. Feche-o e tente de novo.",
    ),
    (
        "failed retrieving file",
        "Falha ao baixar de um mirror. Verifique sua conexão ou force a recarga com -Syyu.",
    ),
    (
        "exists in filesystem",
        "Conflito de arquivos: um arquivo já existe e pertence a outro pacote.",
    ),
    (
        "invalid or corrupted package",
        "Pacote inválido ou assinatura PGP corrompida. Tente atualizar as chaves com pacman-key --refresh-keys.",
    ),
    (
        "could not satisfy dependencies",
        "Dependências não satisfeitas. Leia as mensagens acima antes de continuar.",
    ),
    (
        "breaks dependency",
        "A operação quebraria uma dependência existente. Resolva o conflito antes de continuar.",
    ),
    (
        "database file",
        "O banco de arquivos ainda não foi criado. Rode a atualização do banco (-Fy) primeiro.",
    ),
)


def hint_for(output: str) -> str | None:
    lowered = output.lower()
    for needle, hint in _HINTS:
        if needle in lowered:
            return hint
    return None
