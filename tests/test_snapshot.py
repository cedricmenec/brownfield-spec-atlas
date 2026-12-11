import subprocess
import tempfile
import unittest
from pathlib import Path

from bsa.artifacts import ArtifactError
from bsa.cli import initialize
from bsa.evidence import EvidenceResolver
from bsa.snapshot import SnapshotError
from bsa.workflow import next_task, submit, validate_run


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

    def test_evidence_validates_pinned_blob_and_rejects_tampering(self):
        manifest = initialize(self.source, "HEAD", self.out, [])
        resolver = EvidenceResolver(self.source, manifest["source_commit"])
        (self.source / "file.py").write_text("answer = 43\n")
        evidence = resolver.reference("file.py", 1, 1, "implementation")
        resolver.verify(evidence)
        self.assertEqual(evidence["blob_hash"], self.git(
            "rev-parse", "HEAD:file.py",
        ).decode().strip())
        for patch in (
            {"commit": "a" * 40}, {"path": "missing.py"}, {"path": "../file.py"},
            {"end_line": 2}, {"start_line": 0}, {"blob_hash": "0" * 40},
            {"excerpt_hash": "0" * 64}, {"id": "ev-invalid"},
        ):
            with self.subTest(patch=patch), self.assertRaises(ArtifactError):
                resolver.verify(evidence | patch)
        excluded = EvidenceResolver(self.source, manifest["source_commit"], ["*.py"])
        with self.assertRaises(ArtifactError):
            excluded.verify(evidence)

    def test_simulated_host_exchange(self):
        initialize(self.source, "HEAD", self.out, [])
        before = (self.source / "file.py").read_bytes()
        task = next_task(self.out)["task"]
        with self.assertRaises(ArtifactError):
            submit(self.out, task["id"], {"statement": "Invalid"})
        self.assertEqual(next_task(self.out)["task"], task)
        payload = {"statement": "The answer is 42", "start_line": 1, "end_line": 1}
        bundle = submit(self.out, task["id"], payload)
        self.assertEqual(bundle["claims"][0]["status"], "observed")
        self.assertEqual(validate_run(self.out), {"validated": 1, "pending": 0})
        self.assertIsNone(next_task(self.out)["task"])
        with self.assertRaises(ArtifactError):
            submit(self.out, task["id"], payload)
        self.assertEqual((self.source / "file.py").read_bytes(), before)
