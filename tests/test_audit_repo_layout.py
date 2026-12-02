import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import init_git_repo, run_py


class TestAuditRepoLayout(unittest.TestCase):
    def test_flags_clutter_cruft_empty_deep_and_preserves_standard_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_git_repo(
                root,
                {
                    "README.md": "# Clean project\n",
                    "go.mod": "module example.com/demo\n",
                    "Dockerfile": "FROM scratch\n",
                    "dump.db": "sqlite-bytes",
                    "a/b/c/d/e/f/deep.go": "package f\n",
                },
            )
            (root / "empty_folder").mkdir()
            (root / "runtime.log").write_text("log line\n", encoding="utf-8")
            (root / "old.bak").write_text("backup\n", encoding="utf-8")

            proc = run_py("audit_repo_layout", str(root), "--format", "json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            rep = json.loads(proc.stdout)

            self.assertTrue(rep["git_detected"])
            clutter_map = {item["path"]: item["git"] for item in rep["root_clutter"]}
            self.assertEqual(clutter_map.get("dump.db"), "tracked")
            self.assertEqual(clutter_map.get("runtime.log"), "untracked")
            self.assertNotIn("README.md", clutter_map)
            self.assertNotIn("go.mod", clutter_map)
            self.assertNotIn("Dockerfile", clutter_map)

            cruft_paths = {item["path"] for item in rep["temp_cruft"]}
            self.assertIn("old.bak", cruft_paths)
            self.assertIn("runtime.log", cruft_paths)
            self.assertEqual(rep["empty_dirs"], ["empty_folder"])
            self.assertEqual([item["path"] for item in rep["deep_files"]], ["a/b/c/d/e/f/deep.go"])

    def test_missing_directory_exits_two(self) -> None:
        proc = run_py("audit_repo_layout", "__missing_layout_root__")
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
