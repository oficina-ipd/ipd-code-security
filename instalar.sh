#!/usr/bin/env bash
# IPD Code Security (ICS): instalador para macOS e Linux.
#
#   curl -fsSL https://raw.githubusercontent.com/oficina-ipd/ipd-code-security/main/instalar.sh | bash
#   bash instalar.sh [--destino PASTA] [--versao v0.1.0]
#
# O que faz: copia a pasta da skill para a pasta de skills de cada agente de IA que achar.
# O que não faz: não pede senha de administrador, não instala dependências e não mexe em
# nada fora dessas pastas. Uma instalação anterior vai para ~/.ics-backup antes de ser trocada.
#
# ICS_ORIGEM (opcional): endereço de outro pacote .tar.gz, para testes e espelhos.

set -euo pipefail

ICS_REPO="oficina-ipd/ipd-code-security"
ICS_NOME="ipd-code-security"
ICS_TMP=""
ICS_BACKUP=""
ICS_GUARDADAS=0
DESTINOS=()

# Pasta deste arquivo, quando ele foi baixado ou clonado. Vazio quando chega por "curl | bash".
ICS_AQUI=""
if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  ICS_AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

trap 'if [ -n "$ICS_TMP" ]; then rm -rf "$ICS_TMP"; fi' EXIT

ajuda() {
  cat <<'FIM'
Instala a skill IPD Code Security (ICS) no seu agente de IA.

Uso:
  bash instalar.sh                    instala em cada agente que achar neste computador
  bash instalar.sh --destino PASTA    instala só em PASTA (por exemplo ~/.claude/skills)
  bash instalar.sh --versao v0.1.0    instala uma versão marcada em vez da mais nova

Agentes que ele procura:
  Claude Code (~/.claude)                     -> ~/.claude/skills
  Codex e OpenCode (~/.agents, ~/.codex,
    ~/.config/opencode)                       -> ~/.agents/skills
  Hermes (~/.hermes)                          -> ~/.hermes/skills
  Antigravity (~/.gemini)                     -> ~/.gemini/config/skills
Sem nenhum deles, instala em ~/.claude/skills e ~/.agents/skills.
FIM
}

erro() {
  echo "Erro: $*" >&2
  exit 1
}

aviso() {
  echo "Aviso: $*" >&2
}

adicionar() {
  local pasta="$1" existente
  case "$pasta" in
    "~") pasta="$HOME" ;;
    "~/"*) pasta="$HOME/${pasta#"~/"}" ;;
  esac
  pasta="${pasta%/}"
  [ -n "$pasta" ] || erro "pasta de destino vazia"
  if [ "${#DESTINOS[@]}" -gt 0 ]; then
    for existente in "${DESTINOS[@]}"; do
      if [ "$existente" = "$pasta" ]; then
        return 0
      fi
    done
  fi
  DESTINOS+=("$pasta")
}

detectar() {
  local achou=""
  if [ -d "$HOME/.claude" ]; then
    adicionar "$HOME/.claude/skills"
    achou="$achou Claude Code,"
  fi
  if [ -d "$HOME/.agents" ] || [ -d "$HOME/.codex" ] || [ -d "$HOME/.config/opencode" ]; then
    adicionar "$HOME/.agents/skills"
    achou="$achou Codex/OpenCode,"
  fi
  if [ -d "$HOME/.hermes" ]; then
    adicionar "$HOME/.hermes/skills"
    achou="$achou Hermes,"
  fi
  if [ -d "$HOME/.gemini" ]; then
    adicionar "$HOME/.gemini/config/skills"
    achou="$achou Antigravity,"
  fi
  if [ -z "$achou" ]; then
    echo "Não achei agente instalado. Vou instalar nas pastas padrão (Claude Code e Codex/OpenCode)."
    adicionar "$HOME/.claude/skills"
    adicionar "$HOME/.agents/skills"
  else
    achou="${achou%,}"
    echo "Agentes encontrados:${achou}."
  fi
}

baixar() {
  local versao="$1" ref url arquivo candidata
  if [ -n "$versao" ]; then
    ref="refs/tags/$versao"
  else
    ref="refs/heads/main"
  fi
  url="${ICS_ORIGEM:-https://codeload.github.com/$ICS_REPO/tar.gz/$ref}"
  ICS_TMP="$(mktemp -d "${TMPDIR:-/tmp}/ics-instalar.XXXXXX")"
  arquivo="$ICS_TMP/ics.tar.gz"
  echo "Baixando a ICS ($ICS_REPO, ${versao:-main})..."
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$url" -o "$arquivo" || erro "não consegui baixar $url. Confira a internet e a versão pedida."
  elif command -v wget >/dev/null 2>&1; then
    wget -q -O "$arquivo" "$url" || erro "não consegui baixar $url. Confira a internet e a versão pedida."
  else
    erro "preciso do curl ou do wget para baixar a ICS."
  fi
  mkdir "$ICS_TMP/pacote"
  tar -xzf "$arquivo" -C "$ICS_TMP/pacote" || erro "o pacote baixado veio quebrado. Tente de novo."
  for candidata in "$ICS_TMP"/pacote/*/skills/"$ICS_NOME"; do
    if [ -f "$candidata/SKILL.md" ]; then
      FONTE="$candidata"
      return 0
    fi
  done
  erro "o pacote baixado não tem a pasta skills/$ICS_NOME."
}

guardar_anterior() {
  local alvo="$1" base i
  if [ -z "$ICS_BACKUP" ]; then
    base="$HOME/.ics-backup/$(date +%Y%m%d-%H%M%S)"
    ICS_BACKUP="$base"
    i=2
    while [ -e "$ICS_BACKUP" ]; do
      ICS_BACKUP="$base-$i"
      i=$((i + 1))
    done
  fi
  ICS_GUARDADAS=$((ICS_GUARDADAS + 1))
  mkdir -p "$ICS_BACKUP/$ICS_GUARDADAS"
  mv "$alvo" "$ICS_BACKUP/$ICS_GUARDADAS/"
  echo "$alvo" > "$ICS_BACKUP/$ICS_GUARDADAS/veio-de.txt"
  echo "  versão anterior guardada em $ICS_BACKUP/$ICS_GUARDADAS"
}

instalar_em() {
  local pasta="$1" alvo novo parte
  alvo="$pasta/$ICS_NOME"
  mkdir -p "$pasta" || erro "não consegui criar a pasta $pasta"
  novo="$pasta/.$ICS_NOME.novo.$$"
  rm -rf "$novo"
  mkdir "$novo"
  cp "$FONTE/SKILL.md" "$novo/"
  for parte in scripts references assets; do
    if [ -d "$FONTE/$parte" ]; then
      cp -R "$FONTE/$parte" "$novo/$parte"
    fi
  done
  find "$novo" -type d -name "__pycache__" -prune -exec rm -rf {} +
  find "$novo" -type f \( -name ".DS_Store" -o -name "*.pyc" \) -exec rm -f {} +
  if [ -e "$alvo" ] || [ -L "$alvo" ]; then
    guardar_anterior "$alvo"
  fi
  mv "$novo" "$alvo"
  echo "  instalada em $alvo"
}

checar_python() {
  local py
  py="$(command -v python3 || true)"
  if [ -z "$py" ]; then
    aviso "não achei o python3. A skill funciona sem ele, com a conferência feita à mão."
    aviso "Para a conferência automática, instale o Python 3.9 ou mais novo (python.org)."
    return 0
  fi
  if [ "$(uname -s)" = "Darwin" ] && [ "$py" = "/usr/bin/python3" ] && ! xcode-select -p >/dev/null 2>&1; then
    aviso "o python3 do macOS ainda não está instalado. Rode 'xcode-select --install' (gratuito, da Apple)"
    aviso "ou instale pelo python.org. Sem ele, a skill funciona com a conferência feita à mão."
    return 0
  fi
  if ! "$py" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
    aviso "o python3 desta máquina é mais velho que o 3.9. Atualize pelo python.org para a conferência automática."
  fi
}

main() {
  local versao=""
  FONTE=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --destino)
        [ $# -ge 2 ] || erro "faltou a pasta depois de --destino"
        adicionar "$2"
        shift 2
        ;;
      --destino=*)
        adicionar "${1#*=}"
        shift
        ;;
      --versao)
        [ $# -ge 2 ] || erro "faltou a versão depois de --versao"
        versao="$2"
        shift 2
        ;;
      --versao=*)
        versao="${1#*=}"
        shift
        ;;
      -h | --ajuda | --help)
        ajuda
        exit 0
        ;;
      *)
        erro "opção desconhecida: $1 (veja bash instalar.sh --ajuda)"
        ;;
    esac
  done

  if [ -n "$versao" ]; then
    case "$versao" in
      v*) ;;
      *) versao="v$versao" ;;
    esac
    if ! [[ $versao =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
      erro "versão inválida: $versao (use algo como v0.1.0)"
    fi
  fi

  if [ -z "$versao" ] && [ -n "$ICS_AQUI" ] && [ -f "$ICS_AQUI/skills/$ICS_NOME/SKILL.md" ]; then
    FONTE="$ICS_AQUI/skills/$ICS_NOME"
    echo "Usando a cópia local em $FONTE"
  else
    baixar "$versao"
  fi
  grep -q "^name: $ICS_NOME\$" "$FONTE/SKILL.md" || erro "o SKILL.md encontrado não é o da ICS."

  if [ "${#DESTINOS[@]}" -eq 0 ]; then
    detectar
  fi

  local pasta
  for pasta in "${DESTINOS[@]}"; do
    instalar_em "$pasta"
  done

  checar_python

  echo
  echo "Pronto: IPD Code Security instalada."
  echo "Próximos passos:"
  echo "  1. Se o seu agente estava aberto, feche e abra de novo."
  echo "  2. Abra o agente na pasta do seu projeto e peça: Revisa o meu projeto com a ICS"
  echo "  3. No fim, abra o arquivo .ics/relatorio.html no navegador."
  echo "Para atualizar depois, rode o mesmo comando de novo."
}

main "$@"
