import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).parent


class CorpusTests(unittest.TestCase):
    def test_golden_evidence_and_negative_cases(self):
        ids = set()
        for fixture in ("a", "b", "holdout"):
            golden = json.loads((ROOT / "golden" / f"{fixture}.json").read_text())
            self.assertTrue(golden["requirements"])
            for item in golden["requirements"] + golden["negative_cases"]:
                with self.subTest(fixture=fixture, id=item["id"]):
                    self.assertNotIn(item["id"], ids)
                    ids.add(item["id"])
                    if "evidence" in item:
                        self.assertTrue(item["scenario"])
                        excerpt = self.read_evidence(fixture, item["evidence"])
                        self.assertRegex(excerpt, rf"\breturn {item['http_status']}\b")
                    else:
                        excerpt = self.read_evidence(fixture, item)
                        if item["status"] == "excluded":
                            self.assertIn("BSA_SYNTHETIC_TOKEN_NO_REAL_ACCESS", excerpt)
                        elif item["status"] == "contradicted":
                            self.assertIn("== 204", excerpt)
                            self.assertIn("return 409", self.read_evidence(fixture, item["contrary"]))
                        else:
                            self.assertIsNotNone(re.search(r"^// Obsolete", excerpt))

    def read_evidence(self, fixture, evidence):
        root = ROOT / "fixtures" / fixture
        path = (root / evidence["path"]).resolve()
        self.assertTrue(path.is_relative_to(root.resolve()))
        lines = path.read_text().splitlines()
        start, end = evidence["lines"]
        self.assertTrue(1 <= start <= end <= len(lines))
        return "\n".join(lines[start - 1:end])
