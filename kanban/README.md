# Sequential Kanban Team

Read-only, resumable, fail-closed runner over the 30-case litigation mesh. Processes one case at a time; never writes to case directories or the source database.

## Usage

```bash
python3 -m kanban.runner --limit 3 --smoke
python3 -m kanban.runner                # all cases, resumes from board
python3 -m unittest discover -s kanban/tests -v
```

Flags: `--db` (mesh SQLite), `--board` (state SQLite), `--report-dir`, `--limit`, `--resume`, `--smoke`.

## Stages per case

1. **Claim** — `next_case()` takes one `QUEUED` case and marks it `VERIFYING`.
2. **Ground** — resolve the case directory from the mesh `portfolios.root_path`.
3. **Verify** — file inventory, SHA-256 digest, sub-track count, zero foreign-case path references.
4. **Receipt** — append-only JSON evidence row; status `VERIFIED` or `FAILED`.
5. **Advance** — next case, strictly sequential.

A digest shared by two cases fails both. A missing directory, empty inventory, or foreign reference fails that case. Nothing is silently skipped.

## Outputs

- `kanban/state/board.sqlite3` — `cases`, `receipts`, `events`.
- `kanban/reports/sequential_kanban_report.json` / `.md` — per-case E0 evidence.
- `kanban/reports/cli_smoke.json` — real versions from `fd`, `rg`, `jq`, `bat`, `eza`, `hyperfine` when `--smoke` is used.

## Boundary

No filings, no service of process, no cloud writes, no connector auth, no edits to case directories. Cross-case relationships stay in the mesh `case_links` table; per-case evidence never mixes matters.
