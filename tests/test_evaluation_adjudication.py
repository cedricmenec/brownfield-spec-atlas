import os
import tempfile
import unittest
from pathlib import Path

from test_evaluation_reevaluation import complete, snapshot

from scripts import adjudicate_evaluation as offline
from scripts import evaluate_blind as bench


def review_packet():
    scenario = {
        "given": "the order is cancelled", "when": "cancel is called", "then": "return 409",
        "status": 409, "path": "orders.py", "start_line": 13, "end_line": 14,
    }
    return {"trials": [{
        "trial": "1-b", "target_indices": [0],
        "predictions": [{"scenario": scenario, "evidence": {"id": "ev"},
                         "excerpt": "    if order.state != 'placed':\n        return 409\n"}],
    }]}


def signoff(packet):
    return {"packet_sha256": bench.json_digest(packet), "reviewer": "Independent fixture reviewer",
            "decisions": [{"trial": "1-b", "prediction": 0, "verdict": "supported-extra",
                           "reason": "Distinct 409 branch with no stock mutation",
                           "checks": dict.fromkeys(offline.CHECKS, True), "behavior_id": "cancel-409"}]}


class AdjudicationTests(unittest.TestCase):
    def test_require_proof_status_and_no_duplicates(self):
        packet = review_packet()
        self.assertEqual(offline.adjudicate(packet, signoff(packet)), {"1-b": [0]})
        for update, message in (
            ({"evidence": None}, "evidence"), ({"excerpt": "return 204"}, "evidence"),
        ):
            with self.subTest(update=update):
                stale = signoff(packet)
                packet["trials"][0]["predictions"][0].update(update)
                with self.assertRaisesRegex(ValueError, "unchanged packet"):
                    offline.adjudicate(packet, stale)
                with self.assertRaisesRegex(ValueError, message):
                    offline.adjudicate(packet, signoff(packet))
        packet = review_packet()
        packet["trials"][0]["predictions"].append(packet["trials"][0]["predictions"][0])
        with self.assertRaisesRegex(ValueError, "duplicate behavior"):
            offline.adjudicate(packet, signoff(packet))

    def test_offline_verification_preserves_run_and_checks_receipts(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            original = root / "campaign"
            complete(original, bench.DEFAULT_CAMPAIGN)
            before = snapshot(original)
            replay_folder = root / "replay"
            replay_folder.mkdir()
            packet, _, summary = offline.verify_campaign(original, replay_folder)
            self.assertEqual(len(packet["trials"]), 6)
            self.assertFalse(summary["measurement_gate"])
            self.assertEqual(snapshot(original), before)
            review = original / "1-b-review.json"
            changed = bench.read_json(review)
            changed["decisions"][0]["reason"] = "altered"
            bench.write_json(review, changed)
            retry = root / "retry"
            retry.mkdir()
            with self.assertRaisesRegex(ValueError, "differs from the original receipt"):
                offline.verify_campaign(original, retry)

    @unittest.skipUnless(os.environ.get("BSA_OPENSPEC"), "Pinned OpenSpec CLI not configured")
    def test_extra_stays_out_of_official_export_and_can_be_previewed(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            _, resolver, inventory, ledger, _, manifest = bench.collect_source(root, "b")
            scenario = review_packet()["trials"][0]["predictions"][0]["scenario"]
            frozen = bench.freeze_predictions({"scenarios": [scenario]}, resolver)
            inputs = (root, resolver, inventory, ledger, manifest, frozen,
                      {"matched_predictions": []}, os.environ["BSA_OPENSPEC"])
            self.assertFalse(bench.publish_matches(*inputs))
            self.assertTrue(bench.publish_matches(*inputs, adjudicated_extras=[0]))
            spec = next((root / "run" / "candidate").glob("openspec/specs/*/spec.md"))
            self.assertIn("return 409", spec.read_text(encoding="utf-8"))

    def test_approved_gate_requires_adjudicated_precision_and_all_validations(self):
        summary = {"aggregate": {"matched": 32, "emitted": 36, "golden": 32}}
        trial = {"tracked": 2, "with_status": 2, "eligible": 2, "source_intact": True}
        inputs = {"1-b": (None, None, {"tracked": 2, "eligible": 2},
                           {"units": [1, 2]}, None, None, trial)}
        self.assertFalse(offline.final_gate(summary, inputs, {"1-b": []}, {"1-b": True})["passed"])
        passed = offline.final_gate(summary, inputs, {"1-b": [2]}, {"1-b": True})
        self.assertTrue(passed["passed"])
        self.assertEqual(passed["semantic_precision"], 33 / 36)
        self.assertEqual(passed["golden_precision"], 32 / 36)
        self.assertFalse(offline.final_gate(summary, inputs, {"1-b": [2]}, {"1-b": False})["passed"])
        trial["source_intact"] = False
        self.assertFalse(offline.final_gate(summary, inputs, {"1-b": [2]}, {"1-b": True})["passed"])
