import tempfile
import unittest
from pathlib import Path

from test_blind_evaluation import FakeExternalAPI, FakeTransport, decision

from scripts import compare_evaluations
from scripts import evaluate_blind as bench
from scripts.evaluation_models import COMPARATIVE, LUNA, MODELS, REFERENCE, Campaign


class CampaignTests(unittest.TestCase):
    def test_role_specific_reservations_prices_and_checkpoint(self):
        campaign = Campaign(MODELS[COMPARATIVE], MODELS[REFERENCE], 3_000_000)
        self.assertEqual(campaign.reservation(bench.TRIALS), 2_813_400)
        self.assertEqual(bench.DEFAULT_CAMPAIGN.reservation(bench.TRIALS), 389_844)
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work).resolve()
            transport = FakeTransport(lambda payload: {"scenarios": []})
            client = bench.MeteredAPI("fake", folder / "usage.json", campaign)
            client.client = transport
            for fixture in bench.FIXTURES:
                for repeat in (1, 2):
                    client.request("extract", fixture, repeat, bench.EXTRACT, {"files": []})
            transport.respond = lambda payload: {"decisions": []}
            client.request("review", "a", 1, bench.REVIEW, {"files": []})
            self.assertEqual([payload["model"] for payload in transport.payloads],
                             [COMPARATIVE] * 6 + [REFERENCE])
            self.assertEqual(client.calls[0]["estimated_microusd"], 20)
            self.assertEqual(client.calls[-1]["estimated_microusd"], 8)
            with self.assertRaises(bench.EvaluationError):
                bench.MeteredAPI(None, folder / "usage.json", bench.DEFAULT_CAMPAIGN)

    def test_luna_uses_standard_tiers_and_keeps_reference_request_identical(self):
        model = MODELS[LUNA]
        self.assertEqual(model.cost(1000, 1000), 600)
        self.assertEqual(model.cost(272_000, 1_000), 55_150)
        campaign = Campaign(model, MODELS[REFERENCE], 1_500_000)
        self.assertEqual(campaign.reservation(bench.TRIALS), 1_384_728)
        payload = bench.request_payload(bench.EXTRACT, {"files": []}, model=LUNA)
        self.assertEqual(payload["reasoning_effort"], "none")
        reference = bench.request_payload(bench.EXTRACT, {"files": []})
        self.assertEqual({key: value for key, value in payload.items()
                          if key not in {"reasoning_effort", "model"}},
                         {key: value for key, value in reference.items() if key != "model"})
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work).resolve()
            config = bench.campaign_details(campaign)
            bench.checkpoint_json(folder / "campaign-config.json", config)
            bench.checkpoint_json(folder / "campaign-config.json", config)
            client = bench.MeteredAPI("fake", folder / "usage.json", campaign)
            client.client = FakeTransport(lambda _: {"scenarios": []})
            client.request("extract", "a", 1, bench.EXTRACT, {"files": []})
            self.assertEqual(client.calls[0]["model"], LUNA)
            self.assertEqual(client.calls[0]["estimated_microusd"], 6)
            resumed = bench.MeteredAPI(None, folder / "usage.json", campaign)
            self.assertEqual(resumed.request("extract", "a", 1, bench.EXTRACT, {"files": []}),
                             {"scenarios": []})

    def test_refuses_over_budget_before_transport(self):
        campaign = Campaign(MODELS[COMPARATIVE], MODELS[REFERENCE], 100)
        with tempfile.TemporaryDirectory() as work:
            client = bench.MeteredAPI("fake", Path(work).resolve() / "usage.json", campaign)
            transport = FakeTransport(lambda payload: self.fail("Over-budget request"))
            client.client = transport
            with self.assertRaisesRegex(bench.EvaluationError, "ceiling exceeded"):
                client.request("extract", "a", 1, bench.EXTRACT, {"files": []})
            self.assertFalse(transport.payloads)

    def test_triage_keeps_protocol_and_anchor_findings_distinct(self):
        decision_a = decision(0, "match", "G1")
        predictions = [{"evidence": {"id": "ev1"}, "scenario": {
            "status": 403, "path": "a.py", "start_line": 1, "end_line": 2,
        }}]
        gold = {"requirements": [{
            "id": "G1", "http_status": 403, "evidence": {"path": "a.py", "lines": [6, 8]},
        }]}
        result = compare_evaluations.triage(predictions, gold, {0: decision_a}, set())
        missing = result["missing_golden"][0]
        self.assertEqual(missing["same_path_and_status_candidates"], [0])
        self.assertEqual(missing["compatible_evidence_needs_semantic_review"], [])

    def test_offline_comparison_and_context_guard(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            paths = [root / "reference", root / "comparison"]
            for folder, model in zip(paths, (REFERENCE, COMPARATIVE), strict=True):
                folder.mkdir()
                campaign = Campaign(MODELS[model], MODELS[REFERENCE])
                report = bench.evaluate(folder, FakeExternalAPI(), campaign=campaign)
                bench.write_json(folder / "report.json", report)
                bench.write_json(folder / "usage.json", [])
            result = compare_evaluations.compare(*paths)
            self.assertEqual(result["delta"]["precision"], 0)
            self.assertEqual(result["comparison"]["extractor"], COMPARATIVE)
            context_path = paths[1] / "evaluation-context.json"
            context = bench.read_json(context_path)
            context["extract_instruction"] = "changed"
            bench.write_json(context_path, context)
            with self.assertRaisesRegex(ValueError, "extract_instruction"):
                compare_evaluations.compare(*paths)

    def test_approved_defaults_preserve_models_on_historical_resume(self):
        import argparse

        args = argparse.Namespace(
            resume=False, out=None, extractor_model=None, evaluator_model=None, max_cost_usd=None,
        )
        self.assertEqual(bench.cli_campaign(args).extractor.name, LUNA)
        self.assertEqual(bench.cli_campaign(args).evaluator.name, LUNA)
        args.resume = True
        with tempfile.TemporaryDirectory() as work:
            args.out = Path(work).resolve()
            self.assertEqual(bench.cli_campaign(args), bench.DEFAULT_CAMPAIGN)
            campaign = Campaign(MODELS[LUNA], MODELS[REFERENCE], 1_500_000)
            bench.write_json(args.out / "campaign-config.json", bench.campaign_details(campaign))
            self.assertEqual(bench.cli_campaign(args), campaign)
