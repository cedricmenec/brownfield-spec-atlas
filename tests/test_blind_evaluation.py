import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import evaluate_blind as bench


class FakeExternalAPI:
    def __init__(self):
        self.phases = []

    def request(self, phase, fixture, repeat, instruction, packet):
        self.phases.append(phase)
        if phase == "extract":
            if set(packet) != {"files"} or "gold" in instruction.lower():
                raise AssertionError("Unexpected extraction inputs")
            if any("synthetic-secret" in file["path"] for file in packet["files"]):
                raise AssertionError("Excluded file was sent to extraction")
            file = packet["files"][0]
            line = file["lines"][0][0]
            return {"scenarios": [{
                "path": file["path"], "start_line": line, "end_line": line,
                "given": "Mock", "when": "Mock", "then": "Mock", "status": 200,
            }]}
        if set(packet) != {"files", "predictions", "gold"}:
            raise AssertionError("Reviewer received unexpected data")
        return {"decisions": [{
            "prediction": 0, "verdict": "unsupported", "gold_id": None, "reason": "Mock",
        }]}


class BlindEvaluationTests(unittest.TestCase):
    def test_isolation_and_failure_below_quality_threshold(self):
        client = FakeExternalAPI()
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(bench, "read_json", wraps=bench.read_json) as read:
                result = bench.evaluate(Path(folder).resolve(), client)
            self.assertEqual(len(list(Path(folder).resolve().glob("*-predictions.json"))), 6)
        self.assertEqual(client.phases, ["extract"] * 6 + ["review"] * 6)
        self.assertEqual(read.call_count, 12)
        self.assertFalse(result["passed_measurement_gate"])
        self.assertTrue(all(trial["precision"] == 0 for trial in result["trials"]))
        self.assertTrue(all(trial["with_status"] == trial["tracked"] for trial in result["trials"]))

    def test_budget_reservation_and_wrong_anchor(self):
        self.assertLessEqual(bench.MAX_CALLS * bench.CALL_RESERVE, bench.RUN_CAP)
        gold = {"requirements": [{
            "id": "G1", "http_status": 403, "evidence": {"path": "a.py", "lines": [6, 8]},
        }]}
        predictions = [{"evidence": {"id": "ev"}, "scenario": {
            "status": 403, "path": "a.py", "start_line": 1, "end_line": 2,
        }}]
        review = {"decisions": [{
            "prediction": 0, "verdict": "match", "gold_id": "G1", "reason": "Condition matches",
        }]}
        result = bench.score(predictions, gold, review, [("a.py", 8, 403)])
        self.assertEqual(result["precision"], 0)
        self.assertEqual(result["recall"], 0)
        self.assertEqual(result["baseline_precision_proxy"], 1)

    @unittest.skipUnless(os.environ.get("BSA_OPENSPEC"), "Pinned OpenSpec CLI not configured")
    def test_scored_matches_pass_the_real_candidate_validator(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            _, resolver, summary, ledger, _, manifest = bench.collect_source(root, "a")
            predictions = bench.freeze_predictions({"scenarios": [{
                "path": "invitations.ts", "start_line": 12, "end_line": 12,
                "given": "the caller lacks the admin role", "when": "an invitation is requested",
                "then": "return 403", "status": 403,
            }]}, resolver)
            gold = bench.read_json(bench.ROOT / "tests" / "golden" / "a.json")
            review = {"decisions": [{
                "prediction": 0, "verdict": "match", "gold_id": "F-A-02",
                "reason": "The permission branch returns 403.",
            }]}
            result = bench.score(predictions, gold, review, [])
            self.assertEqual(result["matched_predictions"], [0])
            self.assertTrue(bench.publish_matches(
                root, resolver, summary, ledger, manifest, predictions, result,
                os.environ["BSA_OPENSPEC"],
            ))
            self.assertTrue(list((root / "run" / "candidate").glob("openspec/specs/*/spec.md")))
