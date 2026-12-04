import os
import tempfile
import unittest

from kanban.verify import verify_case


class VerifyTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dir.cleanup()

    def make_case(self, name, files, dirs=()):
        root = os.path.join(self.dir.name, name)
        os.makedirs(root, exist_ok=True)
        for path in files:
            full = os.path.join(root, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as handle:
                handle.write("evidence")
        for folder in dirs:
            os.makedirs(os.path.join(root, folder), exist_ok=True)
        return root

    def test_clean_case_is_verified(self):
        root = self.make_case(
            "CASE_GOOD",
            ["index.md", "03_EVIDENCE_EXHIBITS/exhibit.md"],
            ["SubTrack_A_Jurisdiction"],
        )
        result = verify_case("CASE_GOOD", root, ["CASE_GOOD", "CASE_OTHER"], 1)
        self.assertEqual(result["status"], "VERIFIED")
        self.assertEqual(result["foreign_refs"], [])
        self.assertRegex(result["digest"], r"^[0-9a-f]{64}$")
        self.assertEqual(result["sub_tracks_found"], 1)

    def test_foreign_case_reference_fails_closed(self):
        root = self.make_case("CASE_GOOD", ["CASE_OTHER_MATTER.txt"])
        result = verify_case("CASE_GOOD", root, ["CASE_GOOD", "CASE_OTHER_MATTER"], 0)
        self.assertEqual(result["status"], "FAILED")
        self.assertTrue(any("CASE_OTHER_MATTER" in ref for ref in result["foreign_refs"]))

    def test_missing_directory_fails_closed(self):
        result = verify_case("CASE_GOOD", "/nonexistent/case/path", ["CASE_GOOD"], 0)
        self.assertEqual(result["status"], "FAILED")
        self.assertTrue(any("missing_dir" in e for e in result["errors"]))

    def test_empty_case_fails_closed(self):
        root = self.make_case("CASE_GOOD", [])
        result = verify_case("CASE_GOOD", root, ["CASE_GOOD"], 0)
        self.assertEqual(result["status"], "FAILED")
        self.assertTrue(any("empty_inventory" in e for e in result["errors"]))

    def test_sub_track_dirs_all_exist_is_verified(self):
        root = self.make_case("CASE_GOOD", ["index.md"], ["SubTrack_A"])
        track_dirs = [
            os.path.join(root, "SubTrack_A"),
            os.path.join(root, "SubTrack_B"),
        ]
        os.makedirs(track_dirs[1], exist_ok=True)
        result = verify_case(
            "CASE_GOOD", root, ["CASE_GOOD"], 2, sub_track_dirs=track_dirs
        )
        self.assertEqual(result["status"], "VERIFIED")
        self.assertEqual(result["sub_tracks_found"], 2)

    def test_sub_track_dirs_missing_fails_closed(self):
        root = self.make_case("CASE_GOOD", ["index.md"], ["SubTrack_A"])
        track_dirs = [
            os.path.join(root, "SubTrack_A"),
            os.path.join(root, "SubTrack_Missing"),
        ]
        result = verify_case(
            "CASE_GOOD", root, ["CASE_GOOD"], 2, sub_track_dirs=track_dirs
        )
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["sub_tracks_found"], 1)
        self.assertTrue(any("sub_track_mismatch" in e for e in result["errors"]))

    def test_sub_track_dirs_none_falls_back_to_directory_count(self):
        root = self.make_case("CASE_GOOD", ["index.md"], ["SubTrack_A", "SubTrack_B"])
        result = verify_case("CASE_GOOD", root, ["CASE_GOOD"], 2)
        self.assertEqual(result["status"], "VERIFIED")
        self.assertEqual(result["sub_tracks_found"], 2)


if __name__ == "__main__":
    unittest.main()
