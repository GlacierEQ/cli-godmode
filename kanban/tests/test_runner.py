import os
import sqlite3
import tempfile
import unittest

from kanban.runner import load_cases, load_sub_tracks, render_report, run


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.dir.name, "mesh.sqlite3")
        self.board = os.path.join(self.dir.name, "board.sqlite3")
        self.out = os.path.join(self.dir.name, "reports")
        conn = sqlite3.connect(self.db)
        conn.executescript(
            """
            CREATE TABLE portfolios(portfolio_id TEXT, root_path TEXT);
            CREATE TABLE cases(mesh_key TEXT, case_id TEXT, portfolio_id TEXT, case_dir TEXT, sub_tracks_count INTEGER);
            CREATE TABLE sub_tracks(track_id TEXT, parent_case_id TEXT, track_code TEXT, title TEXT, statutory_anchor TEXT, status TEXT, write_scope_dir TEXT);
            INSERT INTO portfolios VALUES ('p', '"""
            + self.dir.name.replace("'", "''")
            + """');
            """
        )
        self.conn = conn

    def tearDown(self):
        self.conn.close()
        self.dir.cleanup()

    def add_case(self, key, folder, files, foreign=None):
        root = os.path.join(self.dir.name, folder)
        os.makedirs(root, exist_ok=True)
        for name in files:
            with open(os.path.join(root, name), "w", encoding="utf-8") as handle:
                handle.write("x")
        if foreign:
            for name in foreign:
                with open(os.path.join(root, name), "w", encoding="utf-8") as handle:
                    handle.write("x")
        self.conn.execute(
            "INSERT INTO cases VALUES (?, ?, 'p', ?, 0)", (key, key, folder)
        )
        self.conn.commit()
        return root

    def test_sequential_run_and_resume(self):
        self.add_case("CASE_A", "A", ["a_index.md"])
        self.add_case("CASE_B", "B", ["b_index.md"])
        self.add_case("CASE_C", "C", ["c_index.md"], foreign=["CASE_B_note.txt"])
        cases = load_cases(self.db)
        self.assertEqual(len(cases), 3)
        first = run(self.board, cases, ["CASE_A", "CASE_B", "CASE_C"])
        self.assertEqual(first, {"processed": 2, "failed": 1})
        second = run(self.board, cases, ["CASE_A", "CASE_B", "CASE_C"])
        self.assertEqual(second, {"processed": 0, "failed": 0})

    def test_digest_collision_fails_both(self):
        self.add_case("CASE_A", "A", ["same.md"])
        self.add_case("CASE_B", "B", ["same.md"])
        cases = load_cases(self.db)
        result = run(self.board, cases, ["CASE_A", "CASE_B"])
        self.assertEqual(result["processed"], 0)
        self.assertEqual(result["failed"], 2)

    def test_report_rows_match_results(self):
        self.add_case("CASE_A", "A", ["index.md"])
        cases = load_cases(self.db)
        result = run(self.board, cases, ["CASE_A"])
        path = render_report([{"case_id": "CASE_A", "status": "VERIFIED", "errors": []}], self.out)
        self.assertTrue(os.path.isfile(path))
        with open(path, encoding="utf-8") as handle:
            body = handle.read()
        self.assertIn("CASE_A", body)
        self.assertEqual(result["processed"], 1)

    def test_load_sub_tracks_returns_write_scope_dirs(self):
        root = os.path.join(self.dir.name, "CASE_X")
        os.makedirs(root, exist_ok=True)
        self.conn.execute(
            "INSERT INTO cases VALUES (?, ?, 'p', ?, 2)", ("CASE_X", "CASE_X", "CASE_X")
        )
        self.conn.execute(
            "INSERT INTO sub_tracks VALUES (?, ?, 'SubTrack_A', 't', 's', 'EXECUTION_READY', ?)",
            ("CASE_X::SubTrack_A", "CASE_X", os.path.join(root, "SubTrack_A")),
        )
        self.conn.execute(
            "INSERT INTO sub_tracks VALUES (?, ?, 'SubTrack_B', 't', 's', 'EXECUTION_READY', ?)",
            ("CASE_X::SubTrack_B", "CASE_X", os.path.join(root, "SubTrack_B")),
        )
        self.conn.commit()
        dirs = load_sub_tracks(self.db, "CASE_X")
        self.assertEqual(len(dirs), 2)
        self.assertIn(os.path.join(root, "SubTrack_A"), dirs)
        self.assertIn(os.path.join(root, "SubTrack_B"), dirs)


if __name__ == "__main__":
    unittest.main()
