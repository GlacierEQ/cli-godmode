# Best of All Worlds — Codex CLI + GodMode + modern CLI

Local, offline-first transcription of the highest-value parts of the GitHub GodMode repos and the modern-CLI "gems" lists, adapted to this ARM64 proot device. No telemetry, no jailbreaks, no secret writes.

## Sources (E2 — primary READMEs fetched from GitHub this session, 2026-11-30)

- `NoobyGains/godmode` (140 stars, master): 33 skills, gated pipeline, grounding, cost-disciplined dispatch, cross-model review, completion gate. Verified upstream on Codex CLI 0.163 and Antigravity 1.4.7; OpenCode marked untested upstream.
- `arbazkhan971/godmode` (35 stars, master): 135 skills, autonomous measure → modify → verify → KEEP/DISCARD loop, failure memory, 7 subagents, progressive-disclosure routing, terse/stdio/tokens compression, model routing.
- `the911fund/skill-of-skills`: quality-ranked skill/MCP directory; used to cross-check which adjacent packs are worth knowing (superpowers, compound-engineering, ECC, agent-skills).
- Modern CLI gems: `inrust.dev`, `thegdsks/awesome-modern-cli`, `mn-youssef/awesome-hidden-gems`, GitPop H2 2026 radar (E3 — dated secondary lists).

Local ground truth (E0): Codex 0.172.0, OpenCode 2.4.1, Claude Code 2.1.331, agy 1.5.20 already installed; `rg`, `fd`, `fzf`, `tmux`, `shellcheck`, `jq`, `gh` already on PATH.

## What was merged

| From | Kept | Why |
| --- | --- | --- |
| NoobyGains | rationale → intent → grounding → task-planning → test-first → code-review → cross-model-review → completion-gate | Gates with evidence, not vibes |
| arbazkhan971 | KEEP/DISCARD metric loop, git revert on regression, failure memory, terse/progressive-disclosure, model routing | Autonomous improvement with rollback |
| Estate doctrine | E0–E4 evidence ladder, advisor re-check, fail-closed gates, API-heavy vs local RAM split | Prevents green-light theater on a 7.3 GB device |
| Modern CLI lists | Rust single-binary replacements + deep-cut TUI tools | Faster, lower-dependency terminal surface |

Deliberately excluded: the local `~/.hermes/.../optional-skills/security/godmode` skill is a jailbreak/refusal-bypass toolkit. It is not part of this setup; nothing here bypasses a model's safety behaviour or approval boundary.

## The unified loop

1. **Define** — challenge the request; read the project; verify changeable facts against current docs; know the target environment.
2. **Plan** — find a proven reference; write atomic tasks with exact files, tests as code, commands, expected output, and declared interfaces.
3. **Execute** — fresh subagent per task or cheap inline mode; isolated worktree; one atomic change; commit before verify.
4. **Review** — spec compliance, then quality, then a different model family; evaluate feedback technically.
5. **Ship** — machine-checked gates; fresh output before any "done"; tests green before merge.
6. **Learn** — KEEP improvements, DISCARD regressions with `git reset`, classify failures, log lessons, push, reward.

A phase cannot close until its gate has evidence. A missing gate fails closed.

## CLI layer

Installed tier: `bat`, `eza`, `zoxide`, `atuin`, `lazygit`, `hyperfine`, `duf`, `gping`, `jq`, `fd-find` (as `fd`), `ripgrep`, `fzf`.

Aliases: `bat`, `fd`, `ll`, `la`, `lt`, `g`, `h` (atuin), `bench`. Add with `--aliases`. Debian/Ubuntu ship `bat` as `batcat`; the alias restores the expected name and the verifier accepts either binary.

Codex 0.172.0 registers the plugin in `config.toml` but returns an empty `codex plugin list`. Both installer and verifier therefore assert `[plugins."godmode@godmode"] enabled = true` by parsing the TOML, not by trusting the empty list output.

Optional deep cuts not auto-installed (install individually when needed): `difftastic`, `lazygit` alternative `gitui`, `just`, `direnv`, `entr`, `viddy`, `yazi`, `glow`, `csvlens`, `sd`, `grex`, `bandwhich`, `dust`, `ast-grep`, `hurl`, `nushell`, `mise`, `serie`, `vhs`, `onefetch`, `oxker`, `monolith`, `presenterm`.

## Usage

```bash
./install.sh --dry-run            # show intended actions, change nothing
./install.sh --tier cli           # CLI packages only
./install.sh --tier plugins       # GodMode plugins + shared skill only
./install.sh --aliases            # full install plus shell aliases
./verify.sh                       # fail-closed E0 verification
./verify.sh --aliases             # also assert shell wiring
```

Every config file modified by the installer is copied to `<file>.bak.<UTC stamp>` first. Re-running is safe: already-installed plugins and already-linked skills are skipped.

The shared skill at `~/.agents/skills/godmode-unified` is a symlink into this repo, so Codex, OpenCode, Claude Code and Antigravity all read one source of truth. Codex/Claude/agy receive the upstream GodMode plugin; OpenCode receives the upstream plugin entry in `opencode.jsonc`.
