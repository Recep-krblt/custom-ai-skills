import tempfile
import unittest
from pathlib import Path

from tests.helpers import run_py


class TestGenerateRepoMap(unittest.TestCase):
    def test_generate_check_find_callers_stats_and_scope_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "billing.py").write_text(
                "def calc_total(items):\n"
                "    return sum(items)\n\n"
                "def checkout(cart):\n"
                "    return calc_total(cart)\n",
                encoding="utf-8",
            )
            (root / "page.html").write_text(
                '<main id="order-summary"><button id="pay-btn">Pay</button></main>\n',
                encoding="utf-8",
            )

            gen = run_py("generate_repo_map", str(root))
            self.assertEqual(gen.returncode, 0, gen.stderr)
            self.assertTrue((root / ".repo-map.md").is_file())

            fresh = run_py("generate_repo_map", str(root), "--check")
            self.assertEqual(fresh.returncode, 0, fresh.stderr)

            find = run_py("generate_repo_map", str(root), "--find", "calc_total|order-summary")
            self.assertEqual(find.returncode, 0, find.stderr)
            self.assertIn("calc_total", find.stdout)
            self.assertIn("order-summary", find.stdout)

            callers = run_py("generate_repo_map", str(root), "--callers", "calc_total")
            self.assertEqual(callers.returncode, 0, callers.stderr)
            self.assertIn("checkout", callers.stdout)

            stats = run_py("generate_repo_map", str(root), "--stats")
            self.assertEqual(stats.returncode, 0, stats.stderr)
            self.assertIn("billing.py", stats.stdout)

            # Mutating source must make --check detect staleness (exit 2)
            (root / "billing.py").write_text(
                "def calc_total(items):\n"
                "    return sum(items) + 1\n",
                encoding="utf-8",
            )
            stale = run_py("generate_repo_map", str(root), "--check")
            self.assertEqual(stale.returncode, 2)

            # Scoped --in write without --output must refuse overwriting root map
            scoped_err = run_py("generate_repo_map", str(root), "--in", "billing.py")
            self.assertNotEqual(scoped_err.returncode, 0)


if __name__ == "__main__":
    unittest.main()
