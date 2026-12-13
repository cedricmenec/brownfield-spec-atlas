import json
import tempfile
import unittest
from pathlib import Path

from test_blind_evaluation import FakeTransport, decision

from scripts import compare_evaluations
from scripts import evaluate_blind as bench
from scripts.evaluation_models import LUNA, MODELS, REFERENCE, Campaign


def respond(payload):
    packet = json.loads(payload["messages"][1]["content"])
    if "predictions" in packet:
        verdict = "supported-extra" if payload["model"] == LUNA else "unsupported"
        return {"decisions": [decision(index, verdict) for index in range(len(packet["predictions"]))]}
    file = packet["files"][0]
    return {"scenarios": [{
        "path": file["path"], "start_line": 1, "end_line": 1,
        "given": "Mock", "when": "Mock", "then": "Mock", "status": 200,
    }]}


def complete(folder, campaign, source=None):
    folder.mkdir()
    client = bench.MeteredAPI("fake", folder / "usage.json", campaign, review_only=source is not None)
    transport = FakeTransport(respond)
    client.client = transport
    bench.write_json(folder / "campaign-config.json", bench.campaign_details(
        campaign, review_only=source is not None,
    ))
    report = bench.evaluate(folder, client, campaign=campaign, frozen_source=source)
    bench.write_json(folder / "report.json", report)
    return transport, client


def snapshot(folder):
    return {path.name: path.read_bytes() for path in folder.iterdir()}


class ReevaluationTests(unittest.TestCase):
    def test_paired_review_only_campaign_and_comparison(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            first = root / "reference"
            second = root / "luna-extractions"
            third = root / "luna-review"
            compare_campaign = Campaign(MODELS[LUNA], MODELS[REFERENCE], 1_500_000)
            review_campaign = Campaign(MODELS[LUNA], MODELS[LUNA], 2_500_000)
            complete(first, bench.DEFAULT_CAMPAIGN)
            complete(second, compare_campaign)
            source_before = snapshot(second)
            source = bench.FrozenExtractions(second, MODELS[LUNA])
            transport, client = complete(third, review_campaign, source)
            self.assertEqual(source_before, snapshot(second))
            self.assertEqual(len(transport.payloads), 6)
            self.assertEqual([row["phase"] for row in client.calls], ["review"] * 6)
            self.assertTrue(all(payload["model"] == LUNA for payload in transport.payloads))
            self.assertEqual(review_campaign.reservation(bench.TRIALS, review_only=True), 2_249_664)
            result = compare_evaluations.compare(first, second, third)
            self.assertEqual(result["evaluator_delta"]["precision"], 0)
            self.assertEqual(result["evaluator_delta"]["precision_including_supported_extras"], 1)
            self.assertEqual(len(result["fixture_b_evaluator_changes"]), 2)
            pair = compare_evaluations.compare(second, third, vary="evaluator")
            self.assertEqual(pair["evaluator_delta"], result["evaluator_delta"])
            with self.assertRaisesRegex(ValueError, "same evaluator"):
                compare_evaluations.compare(second, third)
            with self.assertRaisesRegex(ValueError, "exact six frozen"):
                compare_evaluations.compare(first, third, vary="evaluator")
            with self.assertRaisesRegex(bench.EvaluationError, "Extraction is forbidden"):
                client.request("extract", "a", 1, bench.EXTRACT, {"files": []})
            resumed = bench.MeteredAPI(None, third / "usage.json", review_campaign, review_only=True)
            saved = bench.read_json(third / "report.json")
            repeated = bench.evaluate(third, resumed, campaign=review_campaign, frozen_source=source)
            self.assertEqual(repeated["aggregate"], saved["aggregate"])

    def test_altered_source_context_blocks_all_reviews(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            second = root / "luna-extractions"
            third = root / "luna-review"
            compare_campaign = Campaign(MODELS[LUNA], MODELS[REFERENCE], 1_500_000)
            complete(second, compare_campaign)
            context = bench.read_json(second / "evaluation-context.json")
            context["review_instruction"] = "modified"
            bench.write_json(second / "evaluation-context.json", context)
            source = bench.FrozenExtractions(second, MODELS[LUNA])
            with self.assertRaisesRegex(bench.EvaluationError, "context changed: review_instruction"):
                complete(third, Campaign(MODELS[LUNA], MODELS[LUNA]), source)
            self.assertFalse((third / "usage.json").exists())

    def test_completed_extractions_can_be_reused_before_source_reviews_finish(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            second = root / "luna-extractions"
            third = root / "luna-review"
            compare_campaign = Campaign(MODELS[LUNA], MODELS[REFERENCE], 1_500_000)
            complete(second, compare_campaign)
            scoring_report = second / "report.json"
            original_report = bench.read_json(scoring_report)
            scoring_report.unlink()
            usage = second / "usage.json"
            bench.write_json(usage, [row for row in bench.read_json(usage) if row["phase"] == "extract"])
            source_before = snapshot(second)
            source = bench.FrozenExtractions(second, MODELS[LUNA])
            transport, _ = complete(third, Campaign(MODELS[LUNA], MODELS[LUNA]), source)
            self.assertEqual(len(transport.payloads), 6)
            self.assertEqual(source_before, snapshot(second))

            bench.write_json(scoring_report, original_report)
            ready_source = bench.FrozenExtractions(second, MODELS[LUNA])
            self.assertEqual(source.provenance, ready_source.provenance)
