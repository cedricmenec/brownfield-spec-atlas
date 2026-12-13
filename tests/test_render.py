import os
import tempfile
import unittest
from pathlib import Path

from test_artifacts import valid_bundle

from bsa.openspec import require_validator, run_validator
from bsa.render import render_candidates


class RenderTests(unittest.TestCase):
    def candidate_bundle(self):
        bundle = valid_bundle()
        bundle["requirements"][0]["export_status"] = "eligible"
        return bundle

    def test_candidate_headings_and_non_exportable_claims(self):
        bundle = self.candidate_bundle()
        spec = render_candidates(bundle)["cap-demo"]
        for marker in (
            "## Purpose", "## Requirements", "### Requirement: Handle success (req-demo)",
            "#### Scenario: scenario-demo", "- **GIVEN** Valid input",
            "- **WHEN** Processing", "- **THEN** Return success", "- Evidence: ev-demo",
        ):
            self.assertIn(marker, spec)
        for status in ("inferred", "unknown", "contradicted"):
            bundle["claims"][0]["status"] = status
            if status == "contradicted":
                bundle["claims"][0]["contrary_evidence_ids"] = ["ev-demo"]
            self.assertEqual(render_candidates(bundle), {})

    @unittest.skipUnless(os.environ.get("BSA_OPENSPEC"), "Pinned OpenSpec CLI not configured")
    def test_pinned_cli_validates_generated_spec(self):
        command = require_validator(os.environ["BSA_OPENSPEC"])
        with tempfile.TemporaryDirectory() as root:
            spec = Path(root) / "openspec" / "specs" / "cap-demo" / "spec.md"
            spec.parent.mkdir(parents=True)
            spec.write_text(render_candidates(self.candidate_bundle())["cap-demo"], encoding="utf-8")
            check = run_validator(command, "validate", "--specs", "--strict", cwd=root, check=False)
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            self.assertIn("spec/cap-demo", check.stdout + check.stderr)
