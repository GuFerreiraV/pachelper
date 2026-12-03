# PacHelper — Design

- **Data:** 2026-11-26
- **Status:** aprovado
- **Autor:** Gustavo + agente
- **Contexto:** app desktop pessoal para CachyOS (Arch) que facilita o uso dos comandos `pacman` documentados em `pacman-comandos.md`.

## Entendimento

- App desktop pessoal, um único usuário e uma máquina, interface em pt-BR.
- Executa os comandos do guia através de GUI: escolher operação, informar pacotes, ver a **prévia exata** do comando, confirmar e executar.
- Execução via `pkexec` + `--noconfirm`, com saída em tempo real e botão de cancelar.
- Escopo completo do guia: instalar/atualizar, buscar, remover, consultar, limpar, `-U`, `-F` e `-D`.
- Busca interativa: resultados em tabela com botão "Instalar".
- Navegação por barra lateral + área principal; painel de saída compartilhado no rodapé.
- Stack Python + PySide6 (Qt6), visual nativo do KDE.
- Histórico apenas em memória durante a sessão (sem gravar em disco).

## Não-objetivos

- AUR (`paru`/`yay`), Flatpak, Snap ou outros gerenciadores.
- Editar `pacman.conf`, mirrors, hooks ou configurações do sistema.
- Multiusuário, sincronização, telemetria.
- Comercialização ou distribuição em repositório.
- Idiomas além de pt-BR.

## Premissas

- Comandos duram de segundos a minutos; a UI nunca bloqueia (`QProcess` assíncrono).
- Nenhuma senha passa pelo app: autenticação via polkit/`pkexec`.
- Comandos são sempre listas de argumentos, nunca strings de shell.
- Dependência externa de runtime: `pacman`, `pacman-contrib` (`paccache`), `pkexec`, `konsole` (fallback) e PySide6.
- Parsing só onde necessário (`-Ss`, `-Qdt`); o restante é exibido como texto.

## Decisões

| # | Decisão | Alternativas | Motivo |
|---|---|---|---|
| 1 | Executor com prévia do comando | gerador/cópia; painel de status; híbrido | O objetivo é executar com menos digitação, mantendo transparência do que roda. |
| 2 | Escopo = todas as seções do guia | só escrita; mínimo diário | O guia já é a especificação; consultas são úteis e baratas de incluir. |
| 3 | Root via `pkexec` | Konsole; senha no app | Não manipula senha; integra com o agente polkit do KDE. |
| 4 | Confirmação no app + `--noconfirm` | sem diálogo; híbrido com terminal | Saída capturada não permite prompts interativos do pacman. |
| 5 | Python + PySide6/Qt6 | GTK4/libadwaita; PyQt6; Electron/Tauri | Nativo no KDE, já instalado, `QProcess` resolve streaming. |
| 6 | Busca interativa | só texto; fora do escopo | Evita copiar/colar nomes de pacote. |
| 7 | Barra lateral + área principal | abas; tela única | Escala para 8 seções sem apertar. |
| 8 | Histórico só da sessão | persistente; sem histórico | Repetição rápida sem criar estado em disco. |
| 9 | Pacote Python modular pequeno | arquivo único; QML | Testável e organizado sem overengineering. |
| 10 | Fallback para Konsole se `pkexec` falhar | abortar | Garante que o usuário consiga concluir a tarefa. |

## Arquitetura

```
pachelper/
├── main.py              # QApplication, tema, janela
├── pacman.py            # operações, montagem de argv, validação, parsers
├── runner.py            # QProcess + pkexec + cancelamento + fallback
└── ui/
    ├── main_window.py   # barra lateral + páginas + painel de saída
    ├── output_panel.py  # saída em tempo real, status, cancelar/limpar
    └── pages/           # uma página fina por seção do guia
```

### Fluxo de uma ação

1. A página coleta os campos e pede o comando ao `pacman.py`.
2. `pacman.py` devolve `argv` (lista), `needs_root`, nível de risco e descrição.
3. A página mostra a prévia e abre o diálogo de confirmação (vermelho se destrutivo).
4. `runner.py` prefixa `pkexec` quando necessário, inicia o `QProcess` e transmite a saída linha a linha.
5. Ao final, exibe código de saída e tempo; **Cancelar** encerra o grupo de processos.

O painel de saída é único e compartilhado; a prévia fica logo acima dele.

### Registro declarativo de operações

Cada operação tem `id`, título, campos, função que devolve `argv`, `needs_root`, risco (`seguro` / `cuidado` / `destrutivo`) e parser opcional. As páginas apenas renderizam campos e chamam o registro.

| Página | Conteúdo |
|---|---|
| Buscar | campo + tabela (`repo/nome`, versão, descrição) com botão **Instalar** |
| Instalar/Atualizar | pacotes, `--needed`, "atualizar antes" (`-Syu`) |
| Remover | pacote + `-R`, `-Rs`, `-Rns` (padrão), `-Rdd` (destrutivo) |
| Consultar | `-Q`, `-Qs`, `-Qi`, `-Ql`, `-Qo`, `-Qe`, `-Qm`, `-Qdt`, `-Qu`, `-Qk` + campo opcional |
| Limpar | órfãos (`-Rns $(pacman -Qdtq)`), `-Sc`, `-Scc`, `paccache -rk2` (campo para `k`) |
| Arquivo local | seletor `.pkg.tar.zst` (`-U`) |
| Fornecedor | atualizar banco (`-Fy`) + termo (`-F`) |
| Motivo | pacote + `--asdeps` / `--asexplicit` |

### Validação

- Nome de pacote: alfanuméricos, `@ . _ + -`, opcional `repo/nome`.
- Caminhos: verificar existência antes de habilitar Executar.
- Campos obrigatórios vazios bloqueiam a execução.
- Parser da busca: linhas `repo/nome versão` + descrição indentada; em formato inesperado, cai para texto puro no painel.

## Execução, segurança e erros

- Um comando por vez; botões desabilitados durante a execução (evita lock do pacman).
- Cada comando em grupo de processos próprio (`setsid`); cancelar envia `SIGTERM` ao grupo e `SIGKILL` após 5 s.
- `pkexec` com código 126/127 ou sem agente polkit → aviso + opção de abrir no Konsole com `sudo pacman ...`.
- `stderr` em vermelho; código de saída sempre visível.
- Dicas para erros comuns: banco travado, mirror 404, conflito de arquivos, assinatura inválida, dependência faltando.
- `-Rdd`, `-Sc` e `-Scc` exigem confirmação extra com texto explícito.
- Operações de escrita sempre pedem confirmação; consultas somente leitura rodam direto.
- Após instalar/remover com sucesso, a busca é revalidada e a lista de órfãos é recarregada.

## Testes

- `unittest` (stdlib) para montagem de `argv`, validação e parsers, com amostras reais de saída do pacman.
- Sem testes automatizados de GUI; smoke test com `QT_QPA_PLATFORM=offscreen` e roteiro manual cobrindo as 8 páginas.

## Entrega

- `run.sh` (`python3 -m pachelper`).
- `pachelper.desktop` em `~/.local/share/applications`.
- Ícone SVG simples.
- App roda como usuário; root apenas via `pkexec`.

## Riscos

1. Cancelar o grupo de processos pode, em raros casos, deixar o pacman terminar — validar no início da implementação.
2. O formato de saída de `-Ss` pode mudar — o app degrada para texto puro.
3. O polkit depende do agente KDE ativo — fallback para Konsole cobre.

## Perguntas em aberto

Nenhuma.
