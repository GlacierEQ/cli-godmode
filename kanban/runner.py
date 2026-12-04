import argparse
import json
import os
import shutil
import sqlite3
import subprocess

from kanban.board import enqueue, init_board, next_case, write_receipt
from kanban.verify import verify_case

DEFAULT_DB = "/root/workspace/data/elite_legal_cases_mesh.sqlite3"
DEFAULT_STATE = os.path.join(os.path.dirname(__file__), "state", "board.sqlite3")
DEFAULT_REPORTS = os.path.join(os.path.dirname(__file__), "reports")


def load_cases(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT c.mesh_key, c.case_id, c.portfolio_id, c.case_dir,
               c.sub_tracks_count, p.root_path
        FROM cases c JOIN portfolios p ON p.portfolio_id = c.portfolio_id
        ORDER BY c.rowid
        """
    ).fetchall()
    cases = []
    for row in rows:
        case_dir = row["case_dir"]
        if not os.path.isabs(case_dir):
            case_dir = os.path.join(row["root_path"], case_dir)
        cases.append(
            {
                "case_id": row["mesh_key"],
                "portfolio": row["portfolio_id"],
                "case_dir": case_dir,
                "sub_track_count": row["sub_tracks_count"] or 0,
            }
        )
    conn.close()
    return cases


def load_sub_tracks(db_path, case_id):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT write_scope_dir FROM sub_tracks WHERE parent_case_id = ?",
        (case_id,),
    ).fetchall()
    conn.close()
    return [row["write_scope_dir"] for row in rows if row["write_scope_dir"]]


def load_case_ids(db_path):
    conn = sqlite3.connect(db_path)
    rows = conn.execute("SELECT mesh_key, case_id FROM cases").fetchall()
    conn.close()
    ids = set()
    for mesh_key, case_id in rows:
        ids.add(mesh_key)
        if case_id:
            ids.add(case_id)
    return sorted(ids)


def _mark_digest_collisions(conn, results):
    groups = {}
    for item in results:
        if item["status"] == "VERIFIED":
            groups.setdefault(item["digest"], []).append(item["case_id"])
    for digest, members in groups.items():
        if len(members) <= 1:
            continue
        for item in results:
            if item["case_id"] in members:
                item["status"] = "FAILED"
                item["errors"] = ["digest_collision:" + digest]
                write_receipt(conn, item["case_id"], "FAILED", dict(item))


def run(board_path, cases, all_case_ids, db_path=None, limit=None):
    init_board(board_path)
    conn = sqlite3.connect(board_path)
    enqueue(conn, cases)
    results = []
    attempted = 0
    while limit is None or attempted < limit:
        case = next_case(conn)
        if case is None:
            break
        attempted += 1
        declared = next(
            (c.get("sub_track_count", 0) for c in cases if c["case_id"] == case["case_id"]),
            0,
        )
        sub_track_dirs = load_sub_tracks(db_path, case["case_id"]) if db_path is not None else None
        evidence = verify_case(
            case["case_id"], case["case_dir"], all_case_ids, declared, sub_track_dirs
        )
        write_receipt(conn, case["case_id"], evidence["status"], evidence)
        results.append(evidence)

    _mark_digest_collisions(conn, results)
    conn.close()
    return {
        "processed": sum(1 for r in results if r["status"] == "VERIFIED"),
        "failed": sum(1 for r in results if r["status"] == "FAILED"),
    }


def render_report(results, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    json_path = os.path.join(out_dir, "sequential_kanban_report.json")
    md_path = os.path.join(out_dir, "sequential_kanban_report.md")
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2, sort_keys=True)
        handle.write("\n")
    lines = [
        "# Sequential Kanban Team — E0 Report",
        "",
        "| Case | Status | Files | SHA-256 | Errors |",
        "| --- | --- | ---: | --- | --- |",
    ]
    for item in results:
        lines.append(
            "| {case_id} | {status} | {file_count} | {digest} | {errors} |".format(
                case_id=item["case_id"],
                status=item["status"],
                file_count=item.get("file_count", 0),
                digest=item.get("digest", "")[:16],
                errors=";".join(item.get("errors", [])),
            )
        )
    with open(md_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    return md_path


def smoke():
    tools = {
        "fd": "fdfind",
        "rg": "rg",
        "jq": "jq",
        "bat": "batcat",
        "eza": "eza",
        "hyperfine": "hyperfine",
    }
    versions = {}
    for name, binary in tools.items():
        if not shutil.which(binary):
            versions[name] = "MISSING"
            continue
        try:
            output = subprocess.run(
                [binary, "--version"],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            line = (output.stdout or output.stderr).splitlines()
            versions[name] = line[0].strip() if line else "EMPTY"
        except (OSError, subprocess.SubprocessError):
            versions[name] = "ERROR"
    return versions


def main():
    parser = argparse.ArgumentParser(description="Sequential litigation kanban runner")
    parser.add_argument("--db", default=DEFAULT_DB)
    parser.add_argument("--board", default=DEFAULT_STATE)
    parser.add_argument("--report-dir", default=DEFAULT_REPORTS)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()

    cases = load_cases(args.db)
    ids = load_case_ids(args.db)
    result = run(args.board, cases, ids, args.db, args.limit)

    if args.smoke:
        versions = smoke()
        os.makedirs(args.report_dir, exist_ok=True)
        with open(
            os.path.join(args.report_dir, "cli_smoke.json"), "w", encoding="utf-8"
        ) as handle:
            json.dump(versions, handle, indent=2, sort_keys=True)
            handle.write("\n")
        print("E0 CLI smoke: " + " ".join(k + "=" + v for k, v in sorted(versions.items())))

    conn = sqlite3.connect(args.board)
    receipts = conn.execute(
        "SELECT case_id, status, evidence FROM receipts ORDER BY id"
    ).fetchall()
    conn.close()
    parsed = [json.loads(r[2]) for r in receipts]
    md_path = render_report(parsed, args.report_dir)
    print(
        "E0 sequential kanban: processed={processed} failed={failed} report={path}".format(
            processed=result["processed"], failed=result["failed"], path=md_path
        )
    )
    return 0 if result["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
