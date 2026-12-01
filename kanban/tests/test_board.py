import os
import sqlite3
import tempfile
import unittest

from kanban.board import counts, enqueue, init_board, next_case, write_receipt


class BoardTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "board.sqlite3")
        init_board(self.path)
        self.conn = sqlite3.connect(self.path)

    def tearDown(self):
        self.conn.close()
        self.dir.cleanup()

    def test_enqueue_and_sequential_claim(self):
        added = enqueue(
            self.conn,
            [
                {"case_id": "A", "portfolio": "p", "case_dir": "/a"},
                {"case_id": "B", "portfolio": "p", "case_dir": "/b"},
                {"case_id": "C", "portfolio": "p", "case_dir": "/c"},
            ],
        )
        self.assertEqual(added, 3)
        self.assertEqual(next_case(self.conn)["case_id"], "A")
        write_receipt(self.conn, "A", "VERIFIED", {"digest": "x"})
        self.assertEqual(next_case(self.conn)["case_id"], "B")
        self.assertEqual(counts(self.conn), {"QUEUED": 1, "VERIFYING": 1, "VERIFIED": 1})

    def test_receipt_is_append_only(self):
        enqueue(self.conn, [{"case_id": "A", "portfolio": "p", "case_dir": "/a"}])
        write_receipt(self.conn, "A", "FAILED", {"errors": ["missing_dir"]})
        write_receipt(self.conn, "A", "VERIFIED", {"digest": "y"})
        rows = self.conn.execute("select status from receipts order by id").fetchall()
        self.assertEqual([r[0] for r in rows], ["FAILED", "VERIFIED"])

    def test_next_case_returns_none_when_drained(self):
        enqueue(self.conn, [{"case_id": "A", "portfolio": "p", "case_dir": "/a"}])
        self.assertIsNotNone(next_case(self.conn))
        write_receipt(self.conn, "A", "VERIFIED", {})
        self.assertIsNone(next_case(self.conn))


if __name__ == "__main__":
    unittest.main()
