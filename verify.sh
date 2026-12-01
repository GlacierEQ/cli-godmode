#!/usr/bin/env bash
set -uo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
FAILURES=0
CHECKALIASES=0

usage() {
  printf 'usage: %s [--aliases] [--help]\n' "$0"
}

pass() {
  printf 'E0: %s\n' "$1"
}

fail() {
  printf 'FAIL: %s\n' "$1"
  FAILURES=$((FAILURES + 1))
}

while (( $# )); do
  case "$1" in
    --aliases) CHECKALIASES=1 ;;
    --help|-h) usage; exit 0 ;;
    *) usage >&2; exit 2 ;;
  esac
  shift
done

check_binary() {
  local name="$1"
  shift
  local candidate
  for candidate in "$name" "$@"; do
    if command -v "$candidate" >/dev/null 2>&1; then
      pass "binary present: $name -> $(command -v "$candidate")"
      return 0
    fi
  done
  fail "binary missing: $name"
}

check_binary bat batcat
for binary in eza zoxide atuin lazygit hyperfine duf gping jq fdfind rg fzf; do
  check_binary "$binary"
done

skill_link="$HOME/.agents/skills/godmode-unified"
if [[ -L "$skill_link" && -e "$skill_link" ]]; then
  pass "shared skill linked: $(readlink -f -- "$skill_link")"
else
  fail "shared skill missing or broken symlink: $skill_link"
fi

skill_file="$skill_link/SKILL.md"
if [[ -f "$skill_file" ]]; then
  pass "shared skill readable: $skill_file"
else
  fail "shared skill SKILL.md unreadable: $skill_file"
fi

codex_state="$(python3 - "$HOME/.codex/config.toml" <<'PY'
import sys
import tomllib

with open(sys.argv[1], "rb") as handle:
    config = tomllib.load(handle)
plugin = config.get("plugins", {}).get("godmode@godmode", {})
print("ENABLED" if plugin.get("enabled") else "DISABLED")
PY
)" || codex_state="UNREADABLE"

if [[ "$codex_state" == "ENABLED" ]]; then
  pass "codex plugin: godmode@godmode enabled in config.toml"
else
  fail "codex plugin: godmode@godmode not enabled (state=$codex_state)"
fi

if timeout 25 agy plugin list --json 2>/dev/null | grep -qi godmode; then
  pass "agy plugin: godmode listed"
else
  fail "agy plugin: godmode not listed"
fi

if timeout 25 claude plugin list 2>/dev/null | grep -qi godmode; then
  pass "claude plugin: godmode listed"
else
  fail "claude plugin: godmode not listed"
fi

opencode_config="$HOME/.config/opencode/opencode.jsonc"
if grep -q 'godmode' "$opencode_config" 2>/dev/null; then
  pass "opencode config: godmode plugin present"
else
  fail "opencode config: godmode plugin absent"
fi

if (( CHECKALIASES )); then
  if grep -Fq "$ROOT_DIR/shell-aliases.sh" "$HOME/.bashrc" 2>/dev/null; then
    pass "bashrc: aliases source line present"
  else
    fail "bashrc: aliases source line absent"
  fi
  if grep -Fq 'zoxide init bash' "$HOME/.bashrc" 2>/dev/null; then
    pass "bashrc: zoxide init present"
  else
    fail "bashrc: zoxide init absent"
  fi
fi

printf 'VERIFY: %s failures\n' "$FAILURES"
if (( FAILURES > 0 )); then
  exit 1
fi
printf 'VERIFY: OK\n'
