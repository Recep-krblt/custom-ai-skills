import sys
import unittest

from tests.helpers import run_py


class TestRunWithTimeout(unittest.TestCase):
    def test_passes_fast_command_and_preserves_exit_code(self) -> None:
        ok = run_py("run_with_timeout", "--timeout", "5", "--", f'"{sys.executable}" -c "print(42)"')
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn("42", ok.stdout)

        fail = run_py("run_with_timeout", "--timeout", "5", "--", f'"{sys.executable}" -c "import sys; sys.exit(3)"')
        self.assertEqual(fail.returncode, 3)

    def test_kills_hung_command_with_124(self) -> None:
        hung = run_py(
            "run_with_timeout",
            "--timeout",
            "0.5",
            "--",
            f'"{sys.executable}" -c "import time; time.sleep(10)"',
            timeout=10.0,
        )
        self.assertEqual(hung.returncode, 124)

    def test_missing_command_exits_two(self) -> None:
        proc = run_py("run_with_timeout", "--timeout", "1")
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main()
