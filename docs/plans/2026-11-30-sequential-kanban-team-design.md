# Sequential Kanban Team design

Date: 2026-11-30. Status: approved by operator on 2026-11-30 ("sequential kanban team").

## Intent

Point the verified CLI/GodMode stack at the whole litigation estate (30 structured cases, 150 sub-tracks) and process cases **strictly one at a time**, producing machine-checkable E0 evidence per case. Serves the operator who needs whole-front visibility without matter cross-contamination. Success: a resumable board, one receipt per case, zero foreign-case references, and an aggregate report.

## Goals, non-goals, anti-goals

- Goals: sequential execution (concurrency 1), Matter Separation, E0 receipts, crash resume, fail-closed gates.
- Non-goals: cloud mining, filing, service of process, changes to case directories, spend of any kind.
- Anti-goals (failure even if it runs): mixing exhibits or citations across matters; treating a summary as established fact; reporting success from file presence alone; silent skip of a case.

## Constraints

- Python 3 stdlib only; no new dependencies. Verified locally: `python3 --version` (see probe), sqlite3 module available.
- Source of truth: `/root/workspace/data/elite_legal_cases_mesh.sqlite3` tables `cases`, `matters`, `sub_tracks`, `case_links`, `portfolios` (schema read 2026-11-30).
- Existing pipeline definition: `/root/workspace/workflows/defs/elite-legal-kanban-team.json` v3.2, every node `concurrency: 1`, matter_separation policy, repair budget 2.
- Legal doctrine: pleadings allege; research reports qualify and state tier. No hedge appears in an operative document from this work.
- Device: ARM64 proot, 7.3 GB; local concurrency 1; no parallel heavy builds.
- Validators exist: `legal-hedge-lint.py`, `legal-cite-check.py`, `enforce_legal_operator_fidelity.py`, `pipeline-lint.py` (all confirmed present 2026-11-30).

## Approach

**Chosen (B, bounded):** a local-only sequential kanban runner that reads the existing mesh DB and workflow contract, executes a fixed five-stage pipeline per case, and persists receipts. Extends the estate's own `elite-legal-kanban-team.json` rather than reimplementing a new orchestration system.

Rejected: (A) read-only audit only — too narrow for "kanban team"; (C) cross-model review — not whole-front.

## Design

- `kanban/board.py`: SQLite board with `cases`, `receipts`, `events`; append-only event log; statuses `QUEUED → VERIFYING → VERIFIED | FAILED`; `next_case` returns one row at a time.
- `kanban/verify.py`: `verify_case(case_id, case_dir, all_case_ids, sub_track_count)` returns evidence dict: path exists, file count, SHA-256 inventory digest, foreign-case path references (must be 0), declared sub-track count vs directory count.
- `kanban/runner.py`: loads cases from the mesh DB, enqueues, runs the loop sequentially, writes receipts and a markdown/JSON report. Flags: `--limit`, `--resume`, `--board`, `--report-dir`, `--smoke`.
- Error handling: fail closed. Missing directory, foreign refs > 0, or digest collision → `FAILED` receipt and non-zero exit. No case is silently skipped.
- Testing: unittest with temp SQLite boards and fixture directories; no writes to the real estate during tests.

## Specification

### Inputs
| Input | Type | Required | Constraints | Default |
|---|---|---|---|---|
| `--limit` | int | no | ≥1 | all cases |
| `--resume` | flag | no | reuse board | off |
| `--board` | path | no | writable | `kanban/state/board.sqlite3` |
| `--report-dir` | path | no | writable | `kanban/reports` |
| `--smoke` | flag | no | exercises CLI gems | off |

### Outputs
| Case | Result | Shape |
|---|---|---|
| success | receipt + report | JSON lines + markdown table |
| missing case dir | FAILED receipt, exit 1 | evidence with `missing_dir` |
| foreign refs | FAILED receipt, exit 1 | list of offending paths |
| duplicate digest | FAILED receipt, exit 1 | both case IDs |

### Acceptance criteria
- [ ] Board enqueues exactly 30 cases from the mesh DB and returns one at a time.
- [ ] Each receipt carries a SHA-256 inventory digest and zero foreign refs.
- [ ] A deliberately contaminated fixture fails closed with the offending path named.
- [ ] A second run with `--resume` does not re-verify already verified cases.
- [ ] Report row count equals total receipt rows (board-wide cumulative); a fresh single run of N cases yields N rows.
- [ ] `--smoke` records real versions from `fd`, `rg`, `jq`, `bat`, `eza`, `hyperfine`.

### Out of scope
- Filings, service, cloud writes, connector auth, pleading edits, cross-model API calls.

## Decisions

- Operator chose: sequential kanban team (option B).
- Agent's call: local-only bounded runner; validators are reported as available but not auto-executed over 30 cases in this pass because their CLI contracts were not yet grounded.
- Agent's call: Python stdlib, unittest, no new dependency.

## Sources

- `/root/workspace/workflows/defs/elite-legal-kanban-team.json` (read 2026-11-30) — concurrency 1, matter separation, repair budget.
- `/root/workspace/workflows/defs/sequential-chunk.json` (read 2026-11-30) — chunk/process/verify/resume.
- `/root/workspace/data/elite_legal_cases_mesh.sqlite3` schema and rows (queried 2026-11-30).
- `/root/workspace/NESTED_LEGAL_ESTATE_MASTER_INDEX.md` (read 2026-11-30) — 30 cases / 150 sub-tracks.
- Legal spine summary via `monolith-legal` MCP (called 2026-11-30) — 47 assigned repos, separation invariant.
