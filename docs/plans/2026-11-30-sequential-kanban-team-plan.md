# Sequential Kanban Team Implementation Plan

> For the executing agent: use `godmode:inline-execution` to run this plan task by task. Steps use checkboxes for tracking.

**Goal:** Deliver a resumable, sequential, fail-closed kanban runner over the 30-case litigation mesh with per-case E0 receipts.
**Design:** `docs/plans/2026-11-30-sequential-kanban-team-design.md`
**Architecture:** Three modules — SQLite board, pure verification function, sequential runner — plus unittest suites. Core logic is stdlib-only and testable with temp fixtures; the real mesh DB is read-only input.

**Stack:** Python 3 stdlib (`sqlite3`, `hashlib`, `pathlib`, `json`, `unittest`), bash for smoke checks.

## Global Constraints

- Concurrency is 1. No parallel case processing, no threads, no multiprocessing.
- Never write to case directories or the mesh DB. All state goes under `kanban/state/` and `kanban/reports/`.
- Fail closed: missing directory, foreign ref, or digest collision produces a FAILED receipt and non-zero exit.
- Case identity is `cases.mesh_key`; cross-links live only in the mesh DB's `case_links` table.
- No new dependencies. No secrets written. No filings or service.

## Review Focus

- A case directory containing another case's key in a path — must fail with the path named (Task 2).
- A resumed run after partial completion — must not re-verify `VERIFIED` cases (Task 1/3).
- Empty or missing case directory — must fail, not produce an empty digest (Task 2).
- Two cases with identical file inventories — digest collision must fail both (Task 3).
- `--limit` combined with a non-empty board — must respect existing statuses (Task 3).

## Sources

- Design document above; sources listed there, all read 2026-11-30.

## File Map

| File | Action | Responsibility |
|---|---|---|
| `kanban/__init__.py` | create | package marker |
| `kanban/board.py` | create | SQLite board schema and status transitions |
| `kanban/verify.py` | create | pure per-case evidence function |
| `kanban/runner.py` | create | sequential orchestration, reports, smoke |
| `kanban/tests/test_board.py` | create | board tests |
| `kanban/tests/test_verify.py` | create | verification tests |
| `kanban/tests/test_runner.py` | create | runner integration tests |

## Task 1: board

**Files:** create `kanban/__init__.py`, `kanban/board.py`, `kanban/tests/test_board.py`.
**Covers:** criteria 1, 3 (resume).

**Interfaces:**
- Produces `init_board(path: str) -> None`
- Produces `enqueue(conn: sqlite3.Connection, cases: list[dict]) -> int`
- Produces `next_case(conn: sqlite3.Connection) -> dict | None`
- Produces `write_receipt(conn: sqlite3.Connection, case_id: str, status: str, evidence: dict) -> None`
- Produces `counts(conn: sqlite3.Connection) -> dict`
- Consumes nothing from earlier tasks.

- [ ] Step 1: write `kanban/tests/test_board.py` with a tempfile board; assert enqueue of 3 cases returns 3, `next_case` returns the first queued case, `write_receipt(..., "VERIFIED", {...})` advances status, `next_case` returns the next queued case, and `counts()` reports `{"VERIFIED": 1, "QUEUED": 2}`. Assert a second `write_receipt` appends a second receipt row.
- [ ] Step 2: run `python3 -m unittest discover -s kanban/tests -v`; expect failure `ModuleNotFoundError: No module named 'kanban.board'`.
- [ ] Step 3: implement `board.py` with tables `cases(case_id TEXT PRIMARY KEY, portfolio TEXT, case_dir TEXT, status TEXT, digest TEXT)`, `receipts(id INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT, status TEXT, evidence TEXT)`, `events(id INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT, message TEXT)`. Statuses `QUEUED`, `VERIFYING`, `VERIFIED`, `FAILED`. `next_case` selects `WHERE status='QUEUED' ORDER BY rowid LIMIT 1` and sets it to `VERIFYING` before returning.
- [ ] Step 4: re-run the test; expect PASS with 3 tests.
- [ ] Step 5: commit `feat(board): resumable sequential case board`.

## Task 2: verification

**Files:** create `kanban/verify.py`, `kanban/tests/test_verify.py`.
**Covers:** criteria 2, 3, 4.

**Interfaces:**
- Consumes nothing from Task 1.
- Produces `verify_case(case_id: str, case_dir: str, all_case_ids: list[str], sub_track_count: int) -> dict` returning keys `status`, `case_id`, `file_count`, `digest`, `foreign_refs`, `sub_tracks_declared`, `sub_tracks_found`, `errors`.

- [ ] Step 1: write tests with `tempfile.TemporaryDirectory`: (a) a clean fixture with 2 files and one `SubTrack_A` dir, sub_track_count=1 → status VERIFIED, foreign_refs=[], 64-hex digest; (b) a fixture containing a file named `CASE_OTHER_MATTER.txt` with `all_case_ids=["CASE_GOOD","CASE_OTHER_MATTER"]` → status FAILED and `foreign_refs` contains that path; (c) missing directory → status FAILED with `errors` containing `missing_dir`.
- [ ] Step 2: run `python3 -m unittest discover -s kanban/tests -v`; expect failure `ModuleNotFoundError: No module named 'kanban.verify'`.
- [ ] Step 3: implement `verify.py`: walk with `os.walk`, skip `.git`, sort relative file paths, SHA-256 over newline-joined names. `foreign_refs` = relative paths containing any other case ID from `all_case_ids`. `sub_tracks_found` = count of directories whose name starts with `SubTrack_`. `status` is FAILED when `errors` non-empty, else VERIFIED.
- [ ] Step 4: re-run; expect PASS with 6 tests.
- [ ] Step 5: commit `feat(verify): matter-isolated case evidence`.

## Task 3: runner

**Files:** create `kanban/runner.py`, `kanban/tests/test_runner.py`.
**Covers:** criteria 1, 2, 3, 4, 5.

**Interfaces:**
- Consumes `init_board`, `enqueue`, `next_case`, `write_receipt`, `counts` from Task 1; `verify_case` from Task 2.
- Produces `load_cases(db_path: str) -> list[dict]`
- Produces `run(board_path: str, cases: list[dict], all_case_ids: list[str], limit: int | None = None) -> dict`
- Produces `render_report(receipts: list[dict], out_dir: str) -> str`

- [ ] Step 1: write tests using a temp SQLite board and a temp mesh DB with 3 cases, two clean dirs and one contaminated dir. Assert: `run(...)` returns `{"processed": 2, "failed": 1}`; a second `run(...)` with the same board returns `{"processed": 0, "failed": 0}` (resume); digest collision forced by identical fixture contents across two cases yields failure for both; `render_report` writes a markdown file whose row count equals processed+failed.
- [ ] Step 2: run tests; expect `ModuleNotFoundError: No module named 'kanban.runner'`.
- [ ] Step 3: implement `runner.py`: `load_cases` reads mesh DB `cases` joined to `portfolios` (resolve relative `case_dir` against `root_path`). `run` loops `next_case()` one at a time, calls `verify_case`, `write_receipt`, accumulates results, and stops at `limit`. On collision, mark both cases FAILED. `render_report` writes `sequential_kanban_report.json` and `.md` into `out_dir`.
- [ ] Step 4: re-run; expect PASS with 9 tests.
- [ ] Step 5: commit `feat(runner): sequential kanban execution`.

## Task 4: smoke and real run

**Files:** modify `kanban/runner.py` (add `smoke()`), create `kanban/reports/` output by running.
**Covers:** criterion 6.

- [ ] Step 1: add a test asserting `smoke()` returns a dict with keys `fd`, `rg`, `jq`, `bat`, `eza`, `hyperfine`, each a non-empty version string when the tool is present, and `"MISSING"` otherwise.
- [ ] Step 2: run the test; expect failure `AttributeError: module 'kanban.runner' has no attribute 'smoke'`.
- [ ] Step 3: implement `smoke()` with `subprocess.run([tool, "--version"])` and `shutil.which` guards. Add `--smoke` CLI flag that includes the result in the report.
- [ ] Step 4: run `python3 -m unittest discover -s kanban/tests -v`; expect PASS. Then run the real bounded pass: `python3 -m kanban.runner --limit 3 --smoke`; expect 3 E0 receipts and exit 0.
- [ ] Step 5: commit `feat(smoke): CLI surface evidence in kanban report`.
