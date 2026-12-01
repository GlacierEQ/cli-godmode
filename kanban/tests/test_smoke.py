import unittest

from kanban.runner import smoke


class SmokeTest(unittest.TestCase):
    def test_cli_surface_versions_are_real(self):
        result = smoke()
        tools = ["fd", "rg", "jq", "bat", "eza", "hyperfine"]
        for tool in tools:
            self.assertIn(tool, result)
            self.assertIsInstance(result[tool], str)
            self.assertNotEqual(result[tool], "MISSING", tool + " not installed")
            self.assertTrue(result[tool].strip(), tool + " returned empty version")


if __name__ == "__main__":
    unittest.main()
