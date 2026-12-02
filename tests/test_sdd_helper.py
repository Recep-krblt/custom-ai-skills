import tempfile
import unittest
from pathlib import Path

from tests.helpers import init_git_repo, run_py


class TestSddHelper(unittest.TestCase):
    def test_fails_closed_outside_git_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            non_git = Path(tmp)
            plan = non_git / "plan.md"
            plan.write_text("## Task 1: Alpha\nDo work\n", encoding="utf-8")
            proc = run_py("sdd_helper", "-C", str(non_git), "workspace", str(plan), cwd=non_git)
            self.assertEqual(proc.returncode, 2)
            self.assertFalse((non_git / ".superpowers").exists())

    def test_repo_dir_flag_before_and_after_subcommand(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            outside = base / "outside"
            repo = base / "repo"
            outside.mkdir()
            repo.mkdir()
            init_git_repo(repo, {"plan.md": "## Task 1: Feature\nStep A\n## Task 2: Next\nStep B\n"})

            ts = run_py("sdd_helper", "-C", str(repo), "task-start", str(repo / "plan.md"), "1", cwd=outside)
            self.assertEqual(ts.returncode, 0, ts.stderr)
            self.assertIn("brief:", ts.stdout)
            self.assertIn("base:", ts.stdout)

            rp_before = run_py("sdd_helper", "-C", str(repo), "review-package", "HEAD", "HEAD", cwd=outside)
            self.assertEqual(rp_before.returncode, 0, rp_before.stderr)

            rp_after = run_py("sdd_helper", "review-package", "HEAD", "HEAD", "-C", str(repo), cwd=outside)
            self.assertEqual(rp_after.returncode, 0, rp_after.stderr)

    def test_task_start_rejects_uncommitted_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            init_git_repo(repo, files=None)
            plan = repo / "plan.md"
            plan.write_text("## Task 1: Empty\nDetails\n", encoding="utf-8")
            proc = run_py("sdd_helper", "-C", str(repo), "task-start", str(plan), "1", cwd=repo)
            self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
