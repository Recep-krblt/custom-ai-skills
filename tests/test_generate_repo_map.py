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

    def test_callers_multi_hop_depth_and_cycle_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pricing.py").write_text(
                "def calc_tax(amount):\n"
                "    return amount * 0.18\n\n"
                "def compute_total(items):\n"
                "    return sum(items) + calc_tax(sum(items))\n\n"
                "def ping(n):\n"
                "    return pong(n - 1) if n > 0 else 0\n\n"
                "def pong(n):\n"
                "    return ping(n - 1) if n > 0 else 0\n",
                encoding="utf-8",
            )
            (root / "orders.py").write_text(
                "from pricing import compute_total\n\n"
                "def checkout(cart):\n"
                "    return compute_total(cart)\n\n"
                "def handle_order(req):\n"
                '    return checkout(req["cart"])\n',
                encoding="utf-8",
            )
            (root / "service.go").write_text(
                "package svc\n\n"
                "type Srv struct{}\n\n"
                "func (s *Srv) Leaf() int { return 1 }\n\n"
                "func (s *Srv) Mid() int { return s.Leaf() }\n\n"
                "func (s *Srv) Top() int { return s.Mid() }\n",
                encoding="utf-8",
            )

            # 1. Default (--depth 1 equivalent) returns compute_total only
            hop1 = run_py("generate_repo_map", str(root), "--callers", "calc_tax")
            self.assertEqual(hop1.returncode, 0, hop1.stderr)
            self.assertIn("compute_total", hop1.stdout)
            self.assertNotIn("handle_order", hop1.stdout)

            # 2. Multi-hop --depth 3 traces calc_tax -> compute_total -> checkout -> handle_order
            hop3 = run_py("generate_repo_map", str(root), "--callers", "calc_tax", "--depth", "3")
            self.assertEqual(hop3.returncode, 0, hop3.stderr)
            self.assertIn("[Hop 1]", hop3.stdout)
            self.assertIn("[Hop 2]", hop3.stdout)
            self.assertIn("[Hop 3]", hop3.stdout)
            self.assertIn("compute_total", hop3.stdout)
            self.assertIn("checkout", hop3.stdout)
            self.assertIn("handle_order", hop3.stdout)

            # 3. Go receiver method chain: Leaf -> Mid (Hop 1) -> Top (Hop 2)
            go_hops = run_py("generate_repo_map", str(root), "--callers", "Leaf", "--depth", "2")
            self.assertEqual(go_hops.returncode, 0, go_hops.stderr)
            self.assertIn("[Hop 1]", go_hops.stdout)
            self.assertIn("[Hop 2]", go_hops.stdout)
            hop1_sec, hop2_sec = go_hops.stdout.split("[Hop 2]", 1)
            self.assertIn("Mid", hop1_sec)
            self.assertIn("Top", hop2_sec)

            # 4. Cycle guard: ping <-> pong must not re-expand ping in Hop 3/4
            cycle = run_py("generate_repo_map", str(root), "--callers", "ping", "--depth", "4")
            self.assertEqual(cycle.returncode, 0, cycle.stderr)
            self.assertIn("pong", cycle.stdout)
            self.assertNotIn("[Hop 3]", cycle.stdout)
            self.assertNotIn("[Hop 4]", cycle.stdout)

            # 5. Invalid depth (< 1) must fail cleanly
            bad = run_py("generate_repo_map", str(root), "--callers", "calc_tax", "--depth", "0")
            self.assertNotEqual(bad.returncode, 0)
            self.assertTrue(bad.stderr.strip())


if __name__ == "__main__":
    unittest.main()
