import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bsa.budget import configure_budget, usage_report
from bsa.locking import run_lock

RESERVE = """
import sys
from pathlib import Path
from bsa.budget import BudgetExhausted, reserve_submission

try:
    reserve_submission(Path(sys.argv[1]), sys.argv[2])
except BudgetExhausted:
    sys.exit(4)
"""


class PortableBudgetTests(unittest.TestCase):
    def test_concurrent_processes_do_not_overspend(self):
        with tempfile.TemporaryDirectory() as temporary:
            run = Path(temporary).resolve()
            configure_budget(run, 3, 60, False)

            def submit(index):
                return subprocess.run(
                    [sys.executable, "-c", RESERVE, str(run), f"task-{index}"],
                    check=False, timeout=45, capture_output=True,
                )

            with ThreadPoolExecutor(max_workers=8) as pool:
                results = list(pool.map(submit, range(8)))
            self.assertEqual(
                sorted(result.returncode for result in results),
                [0, 0, 0, 4, 4, 4, 4, 4],
                [result.stderr for result in results],
            )
            ledger = usage_report(run)
            self.assertEqual(ledger["submissions"], 3)
            self.assertEqual(sum(ledger["attempts"].values()), 3)
            self.assertIsNone(ledger["cost_micros"])

    def test_lock_rejects_hard_link_and_preserves_original(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            original = root / "original"
            original.write_bytes(b"unchanged")
            alias = root / ".usage.lock"
            os.link(original, alias)
            with self.assertRaises(OSError), run_lock(alias):
                self.fail("An alias must never be locked")
            self.assertEqual(original.read_bytes(), b"unchanged")
            self.assertFalse((root / "usage.json").exists())

    @unittest.skipIf(os.name == "nt", "FIFO is a POSIX file type")
    def test_lock_rejects_fifo_without_blocking(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary).resolve() / ".usage.lock"
            os.mkfifo(target)
            with self.assertRaises(OSError), run_lock(target):
                self.fail("A FIFO must never be locked")
