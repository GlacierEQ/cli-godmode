#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
DRY_RUN=0
TIER="all"
ALIASES=0
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

CLI_PACKAGES=(bat eza zoxide atuin lazygit hyperfine duf gping jq fd-find ripgrep fzf)

usage() {
  printf 'usage: %s [--dry-run] [--tier cli|plugins|all] [--aliases] [--help]\n' "$0"
}

log() {
  printf '[%s] %s\n' "$STAMP" "$*"
}

run() {
  if (( DRY_RUN )); then
    log "DRY-RUN: $*"
    return 0
  fi
  log "RUN: $*"
  "$@"
}

backup_file() {
  local file="$1"
  [[ -f "$file" ]] || return 0
  local dest="${file}.bak.${STAMP}"
  if (( DRY_RUN )); then
    log "DRY-RUN: backup $file -> $dest"
    return 0
  fi
  if [[ ! -e "$dest" ]]; then
    cp -p -- "$file" "$dest"
    log "BACKUP: $file -> $dest"
  fi
}

while (( $# )); do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --aliases) ALIASES=1 ;;
    --tier)
      shift
      TIER="${1:-}"
      case "$TIER" in
        cli|plugins|all) ;;
        *) usage >&2; exit 2 ;;
      esac
      ;;
    --help|-h) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
  shift
done

log "TIER=$TIER DRY_RUN=$DRY_RUN ALIASES=$ALIASES"

install_cli() {
  local missing=()
  local pkg
  for pkg in "${CLI_PACKAGES[@]}"; do
    if ! dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -q 'install ok installed'; then
      missing+=("$pkg")
    fi
  done
  if (( ${#missing[@]} == 0 )); then
    log "CLI: all ${#CLI_PACKAGES[@]} packages present"
    return 0
  fi
  log "CLI: installing ${#missing[@]} packages: ${missing[*]}"
  run env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${missing[@]}"
}

codex_has_godmode() {
  python3 - "$HOME/.codex/config.toml" <<'PY' 2>/dev/null | grep -q '^ENABLED$'
import sys
import tomllib

try:
    with open(sys.argv[1], "rb") as handle:
        config = tomllib.load(handle)
except (OSError, tomllib.TOMLDecodeError):
    print("DISABLED")
else:
    plugin = config.get("plugins", {}).get("godmode@godmode", {})
    print("ENABLED" if plugin.get("enabled") else "DISABLED")
PY
}

agy_has_godmode() {
  timeout 25 agy plugin list --json 2>/dev/null | grep -qi godmode
}

claude_has_godmode() {
  python3 - "$HOME/.claude/plugins/installed_plugins.json" <<'PY' 2>/dev/null && return 0
import json, os, sys
try:
    with open(sys.argv[1], encoding="utf-8") as handle:
        data = json.load(handle)
    entries = data.get("plugins", {}).get("godmode@godmode", [])
    ok = any(isinstance(e, dict) and e.get("installPath") and os.path.isdir(e["installPath"]) for e in entries)
    raise SystemExit(0 if ok else 1)
except Exception:
    raise SystemExit(1)
PY
  timeout 25 claude plugin list 2>/dev/null | grep -qi godmode
}

install_plugins() {
  if command -v codex >/dev/null 2>&1; then
    if codex_has_godmode; then
      log "CODEX: godmode already installed"
    else
      run codex plugin marketplace add NoobyGains/godmode
      run codex plugin add godmode@godmode
    fi
  else
    log "CODEX: binary absent, skipped"
  fi

  if command -v agy >/dev/null 2>&1; then
    if agy_has_godmode; then
      log "AGY: godmode already installed"
    else
      run agy plugin install https://github.com/NoobyGains/godmode
    fi
  else
    log "AGY: binary absent, skipped"
  fi

  if command -v claude >/dev/null 2>&1; then
    if claude_has_godmode; then
      log "CLAUDE: godmode already installed"
    else
      run claude plugin marketplace add NoobyGains/godmode
      run claude plugin install godmode@godmode
    fi
  else
    log "CLAUDE: binary absent, skipped"
  fi

  local opencode_config="$HOME/.config/opencode/opencode.jsonc"
  if command -v opencode >/dev/null 2>&1 && [[ -f "$opencode_config" ]]; then
    if grep -q 'godmode' "$opencode_config"; then
      log "OPENCODE: godmode already configured"
    else
      backup_file "$opencode_config"
      if (( DRY_RUN )); then
        log "DRY-RUN: add plugins entry to $opencode_config"
      else
        python3 - "$opencode_config" <<'PY'
import json
import sys

path = sys.argv[1]
with open(path, encoding="utf-8") as handle:
    config = json.load(handle)
plugins = config.get("plugins", [])
entry = "godmode@git+https://github.com/NoobyGains/godmode.git"
if entry not in plugins:
    plugins.append(entry)
config["plugins"] = plugins
with open(path, "w", encoding="utf-8") as handle:
    json.dump(config, handle, indent=2)
    handle.write("\n")
PY
        log "OPENCODE: plugins entry written"
      fi
    fi
  else
    log "OPENCODE: binary or config absent, skipped"
  fi
}

install_shared_skill() {
  local source_dir
  local skill_name
  local target_dir
  local linked=0
  run mkdir -p -- "$HOME/.agents/skills"
  for source_dir in "$ROOT_DIR"/skills/*; do
    [[ -d "$source_dir" ]] || continue
    skill_name="$(basename -- "$source_dir")"
    target_dir="$HOME/.agents/skills/$skill_name"
    if [[ -L "$target_dir" && "$(readlink -f -- "$target_dir")" == "$(readlink -f -- "$source_dir")" ]]; then
      log "SHARED-SKILL[$skill_name]: already linked"
      linked=$((linked + 1))
      continue
    fi
    if [[ -L "$target_dir" || -e "$target_dir" ]]; then
      log "SHARED-SKILL[$skill_name]: replacing existing entry at $target_dir"
      run rm -rf -- "$target_dir"
    fi
    run ln -s -- "$source_dir" "$target_dir"
    log "SHARED-SKILL[$skill_name]: $target_dir -> $source_dir"
    linked=$((linked + 1))
  done
  if (( linked == 0 )); then
    log "SHARED-SKILL: no skills found under $ROOT_DIR/skills"
    return 1
  fi
}

install_aliases() {
  local rc="$HOME/.bashrc"
  local marker="$ROOT_DIR/shell-aliases.sh"
  if ! grep -Fq "$marker" "$rc" 2>/dev/null; then
    backup_file "$rc"
    if (( DRY_RUN )); then
      log "DRY-RUN: append aliases source line to $rc"
    else
      printf '\nsource "%s"\n' "$marker" >> "$rc"
      log "ALIASES: source line appended"
    fi
  else
    log "ALIASES: already sourced"
  fi
  if ! grep -Fq 'zoxide init bash' "$rc" 2>/dev/null; then
    if (( DRY_RUN )); then
      log "DRY-RUN: append zoxide init to $rc"
    else
      cat >> "$rc" <<'ZOXIDE'
eval "$(zoxide init bash)"
ZOXIDE
      log "ZOXIDE: init line appended"
    fi
  else
    log "ZOXIDE: init already present"
  fi
}

case "$TIER" in
  cli) install_cli ;;
  plugins)
    install_plugins
    install_shared_skill
    ;;
  all)
    install_cli
    install_plugins
    install_shared_skill
    (( ALIASES )) && install_aliases
    ;;
esac

log "INSTALL COMPLETE (tier=$TIER)"
