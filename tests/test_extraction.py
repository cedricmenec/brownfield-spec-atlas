import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from bsa.artifacts import ArtifactError
from bsa.cli import initialize
from bsa.extraction import extract_requirements

ROOT = Path(__file__).parent
OBSERVATIONS = {
    "a": ("invitations.ts", [
        ("Hide invitations when disabled", "flag off", "return 404", "alternate", 11, 11),
        ("Restrict invitations to admins", "non-admin", "return 403", "error", 12, 12),
        ("Require active tenant", "inactive tenant", "return 403", "invariant", 14, 14),
        ("Reject repeated addresses", "duplicate email", "return 409", "error", 15, 15),
        ("Enforce pending quota", "quota reached", "return 429", "invariant", 16, 16),
        ("Create one invitation", "valid invitation", "return 201", "nominal", 17, 18),
    ]),
    "b": ("orders.py", [
        ("Require authentication", "unauthenticated", "return 401", "error", 2, 3),
        ("Require positive in-stock quantity", "invalid quantity or insufficient stock",
         "return 409", "invariant", 4, 5),
        ("Decrement available stock", "valid order", "return 201", "nominal", 6, 7),
        ("Restrict cancellation to owner", "non-owner", "return 403", "error", 11, 12),
        ("Restore stock on first cancellation", "cancel placed order", "return 204",
         "nominal", 15, 17),
        ("Apply refunds to cancelled orders", "refund succeeded for cancelled order",
         "return 204", "alternate", 21, 23),
    ]),
}


class ExtractionTests(unittest.TestCase):
    def test_structured_fixture_comparison(self):
        for fixture, (filename, rows) in OBSERVATIONS.items():
            with tempfile.TemporaryDirectory() as folder, self.subTest(fixture=fixture):
                source = Path(folder) / "source"
                source.mkdir()
                (source / filename).write_bytes((ROOT / "fixtures" / fixture / filename).read_bytes())
                subprocess.run(["git", "init", "-q", source], check=True)
                subprocess.run(["git", "-C", source, "add", filename], check=True)
                subprocess.run(["git", "-C", source, "-c", "user.name=BSA", "-c",
                                "user.email=bsa@example.invalid", "commit", "-qm", "Synthetic"],
                               check=True)
                manifest = initialize(source, "HEAD", Path(folder) / "run", [])
                domain = {"source_commit": manifest["source_commit"], "capabilities": [{"id": "cap"}]}
                responses = [{
                    "capability_id": "cap", "title": title, "behavior": title,
                    "scenarios": [{
                        "given": [condition], "when": "operation is requested", "then": [outcome],
                        "type": variant, "anchor": {
                            "path": filename, "start_line": first, "end_line": last,
                        },
                    }],
                } for title, condition, outcome, variant, first, last in rows]
                bundle = extract_requirements(source, manifest, domain, responses)
                evidence = {item["id"]: item for item in bundle["evidence"]}
                actual = set()
                for req in bundle["requirements"]:
                    self.assertEqual(req["export_status"], "pending")
                    case = req["scenarios"][0]
                    anchor = evidence[case["evidence_ids"][0]]
                    actual.add((case["given"][0], case["then"][0],
                                anchor["start_line"], anchor["end_line"]))
                golden = json.loads((ROOT / "golden" / f"{fixture}.json").read_text())
                expected = {
                    (item["scenario"], f"return {item['http_status']}", *item["evidence"]["lines"])
                    for item in golden["requirements"]
                }
                self.assertEqual(actual, expected)
                with self.assertRaises(ArtifactError):
                    extract_requirements(source, manifest, domain, responses + responses[:1])
