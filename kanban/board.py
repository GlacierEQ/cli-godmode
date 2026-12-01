import json
import os
import sqlite3


def init_board(path):
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS cases (
            case_id TEXT PRIMARY KEY,
            portfolio TEXT NOT NULL,
            case_dir TEXT NOT NULL,
            status TEXT NOT NULL,
            digest TEXT
        );
        CREATE TABLE IF NOT EXISTS receipts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            status TEXT NOT NULL,
            evidence TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            case_id TEXT NOT NULL,
            message TEXT NOT NULL
        );
        """
    )
    conn.commit()
    conn.close()


def enqueue(conn, cases):
    added = 0
    for case in cases:
        cursor = conn.execute(
            "INSERT OR IGNORE INTO cases(case_id, portfolio, case_dir, status) VALUES (?, ?, ?, 'QUEUED')",
            (case["case_id"], case["portfolio"], case["case_dir"]),
        )
        added += cursor.rowcount
        if cursor.rowcount:
            conn.execute(
                "INSERT INTO events(case_id, message) VALUES (?, ?)",
                (case["case_id"], "QUEUED"),
            )
    conn.commit()
    return added


def next_case(conn):
    row = conn.execute(
        "SELECT case_id, portfolio, case_dir, status FROM cases WHERE status='QUEUED' ORDER BY rowid LIMIT 1"
    ).fetchone()
    if row is None:
        return None
    conn.execute(
        "UPDATE cases SET status='VERIFYING' WHERE case_id=?", (row[0],)
    )
    conn.execute(
        "INSERT INTO events(case_id, message) VALUES (?, ?)", (row[0], "VERIFYING")
    )
    conn.commit()
    return {"case_id": row[0], "portfolio": row[1], "case_dir": row[2], "status": row[3]}


def write_receipt(conn, case_id, status, evidence):
    conn.execute(
        "INSERT INTO receipts(case_id, status, evidence) VALUES (?, ?, ?)",
        (case_id, status, json.dumps(evidence, sort_keys=True)),
    )
    conn.execute("UPDATE cases SET status=?, digest=? WHERE case_id=?", (status, evidence.get("digest", ""), case_id))
    conn.execute(
        "INSERT INTO events(case_id, message) VALUES (?, ?)", (case_id, status)
    )
    conn.commit()


def counts(conn):
    rows = conn.execute(
        "SELECT status, COUNT(*) FROM cases GROUP BY status ORDER BY status"
    ).fetchall()
    return {row[0]: row[1] for row in rows}
