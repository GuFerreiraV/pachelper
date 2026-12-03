# Guia de comandos do pacman

Os comandos do pacman são formados por **uma operação** em maiúscula (`-S`, `-R`, `-Q`, `-U`, `-F`) mais **modificadores** em minúscula (`y`, `u`, `s`, `n`, `i`…). Por exemplo, `-Syu` é a operação `S` com os modificadores `y` e `u`.

## 1. Instalar e atualizar (`-S` = sync)

| Comando | O que faz |
|---|---|
| `sudo pacman -S pacote` | Instala um pacote |
| `sudo pacman -S pac1 pac2` | Instala vários pacotes |
| `sudo pacman -Syu` | Sincroniza os repositórios e atualiza o sistema inteiro |
| `sudo pacman -Syyu` | Faz o mesmo, mas baixa de novo a lista dos repositórios. Use depois de trocar de mirror |
| `sudo pacman -S --needed pacote` | Pula os pacotes que já estão atualizados (útil em scripts) |
| `sudo pacman -Syu pacote` | Atualiza o sistema e instala o pacote no mesmo comando |

```bash
sudo pacman -S git neovim htop
sudo pacman -S --needed base-devel
```

> ⚠️ **Nunca use `pacman -Sy pacote`** (sincronizar sem o `u`). Isso faz uma "atualização parcial": o pacote novo é instalado sobre bibliotecas antigas e pode quebrar o sistema. Use sempre `-Syu`.

## 2. Pesquisar nos repositórios

| Comando | O que faz |
|---|---|
| `pacman -Ss termo` | Procura o termo no nome e na descrição dos pacotes |
| `pacman -Si pacote` | Mostra os detalhes de um pacote do repositório (versão, dependências, tamanho) |
| `pacman -Sg grupo` | Lista os pacotes de um grupo |

```bash
pacman -Ss docker
pacman -Si nodejs
```

## 3. Remover (`-R`)

| Comando | O que faz |
|---|---|
| `sudo pacman -R pacote` | Remove só o pacote |
| `sudo pacman -Rs pacote` | Remove o pacote e as dependências que mais nada usa |
| `sudo pacman -Rns pacote` | Faz o mesmo que `-Rs` e também apaga os configs `.pacnew`/backup (**o mais usado**) |
| `sudo pacman -Rdd pacote` | Remove ignorando as dependências. Perigoso, use só se souber o que está fazendo |

```bash
sudo pacman -Rns firefox
```

## 4. Consultar os pacotes instalados (`-Q` = query)

| Comando | O que faz |
|---|---|
| `pacman -Q` | Lista todos os pacotes instalados |
| `pacman -Qs termo` | Procura entre os pacotes instalados |
| `pacman -Qi pacote` | Mostra os detalhes de um pacote instalado (data de instalação, motivo, quem depende dele) |
| `pacman -Ql pacote` | Lista os arquivos que o pacote instalou |
| `pacman -Qo /caminho/arquivo` | Diz a qual pacote um arquivo pertence |
| `pacman -Qe` | Lista os pacotes que você instalou explicitamente |
| `pacman -Qm` | Lista os pacotes "estrangeiros" (AUR ou instalados à mão) |
| `pacman -Qdt` | Lista os **órfãos**, dependências que nada mais usa |
| `pacman -Qu` | Lista as atualizações disponíveis |
| `pacman -Qk pacote` | Verifica se algum arquivo do pacote está faltando |

```bash
pacman -Qo /usr/bin/python
pacman -Qi linux-cachyos | grep Version
pacman -Qe | wc -l        # quantos pacotes você instalou
```

## 5. Limpeza

```bash
# Remover todos os órfãos
sudo pacman -Rns $(pacman -Qdtq)

# Limpar o cache (mantém só as versões instaladas)
sudo pacman -Sc

# Limpar o cache inteiro (perde a opção de fazer downgrade pelo cache)
sudo pacman -Scc

# Melhor opção: manter as 2 últimas versões de cada pacote (precisa do pacman-contrib)
sudo paccache -rk2
```

O cache fica em `/var/cache/pacman/pkg/`.

## 6. Instalar um arquivo local ou de uma URL (`-U`)

```bash
sudo pacman -U ./pacote-1.0-1-x86_64.pkg.tar.zst
sudo pacman -U /var/cache/pacman/pkg/pacote-versão-antiga.pkg.tar.zst   # downgrade
```

## 7. Procurar qual pacote fornece um arquivo (`-F`)

Isso serve inclusive para pacotes que você ainda não instalou:

```bash
sudo pacman -Fy          # atualiza o banco de arquivos (uma vez)
pacman -F ifconfig       # → core/net-tools
```

Ajuda muito quando aparece um "command not found".

## 8. Marcar o motivo da instalação (`-D`)

```bash
sudo pacman -D --asdeps pacote      # marca como dependência (vira órfão se nada usar)
sudo pacman -D --asexplicit pacote  # marca como instalado por você (protege da limpeza de órfãos)
```

## Flags úteis em qualquer operação

| Flag | Efeito |
|---|---|
| `--noconfirm` | Não pede confirmação (para scripts) |
| `--needed` | Não reinstala o que já está atualizado |
| `--overwrite '/caminho/*'` | Sobrescreve arquivos em conflito |
| `-v` | Saída detalhada |
| `--ignore pacote` | Ignora um pacote nesta atualização |
