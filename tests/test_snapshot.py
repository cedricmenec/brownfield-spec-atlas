import subprocess
import tempfile
import unittest
from pathlib import Path

from bsa.cli import initialize
from bsa.snapshot import SnapshotError


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        (self.source / "file.py").write_text("answer = 42\n")
        self.git("init", "-q")
        self.git("add", "file.py")
        self.git("-c", "user.name=BSA", "-c", "user.email=bsa@example.invalid",
                 "commit", "-qm", "Synthetic source")
        self.out = self.root / "run"

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.source), *args])

    def test_pins_commit_and_reuses_configuration(self):
        before = {p.relative_to(self.source): p.read_bytes()
                  for p in self.source.rglob("*") if p.is_file()}
        first = initialize(self.source, "HEAD", self.out, ["z", "z", "a"])
        self.assertEqual(first["source_commit"], self.git("rev-parse", "HEAD").decode().strip())
        self.assertEqual(first, initialize(self.source, "HEAD", self.out, ["a", "z"]))
        with self.assertRaises(SnapshotError):
            initialize(self.source, "HEAD", self.out, [])
        self.assertEqual(before, {p.relative_to(self.source): p.read_bytes()
                                 for p in self.source.rglob("*") if p.is_file()})

    def test_rejects_bad_commit_overlap_and_symlinks(self):
        link = self.root / "link"
        link.symlink_to(self.source, target_is_directory=True)
        for repo, ref, out in (
            (self.source, "missing", self.out),
            (self.source, "HEAD", self.source / "run"),
            (self.source, "HEAD", self.root),
            (self.source, "HEAD", link / "run"),
            (link, "HEAD", self.out),
        ):
            with self.subTest(repo=repo, ref=ref, out=out), self.assertRaises(SnapshotError):
                initialize(repo, ref, out, [])
        self.assertFalse(self.out.exists())
        self.assertFalse((self.source / "run").exists())
