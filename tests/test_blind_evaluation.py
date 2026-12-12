import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import evaluate_blind as bench


class FakeExternalAPI:
    def __init__(self):
        self.phases = []

    def request(self, phase, fixture, repeat, instruction, packet, **kwargs):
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
        self.assertEqual(read.call_count, 9)
        self.assertFalse(result["passed_measurement_gate"])
        self.assertTrue(all(trial["precision"] == 0 for trial in result["trials"]))
        self.assertTrue(all(trial["with_status"] == trial["tracked"] for trial in result["trials"]))

    def test_budget_reservation_and_wrong_anchor(self):
        self.assertLessEqual(bench.DEFAULT_CAMPAIGN.reservation(bench.TRIALS), bench.MAX_BUDGET)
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


BAD_B = {
    "prediction": 2, "verdict": "match", "gold_id": None,
    "reason": "The prediction describes a scenario where the order is not in a 'placed' state, "
              "which is not covered by the gold scenarios.",
}


def decision(index, verdict="unsupported", golden=None):
    return {"prediction": index, "verdict": verdict, "gold_id": golden, "reason": "Review"}


class FakeTransport:
    def __init__(self, respond):
        self.respond = respond
        self.payloads = []

    def open(self, request, timeout):
        payload = json.loads(request.data)
        self.payloads.append(payload)
        value = self.respond(payload)
        body = json.dumps({
            "model": payload["model"], "usage": {"prompt_tokens": 10, "completion_tokens": 10},
            "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(value)}}],
        }).encode()
        response = io.BytesIO(body)
        response.headers = {}
        return response


def seed_legacy(destination):
    records, fixtures = [], {}

    def add(phase, fixture, repeat, instruction, packet, response):
        records.append({
            "phase": phase, "fixture": fixture, "repeat": repeat, "status": "complete",
            "model": bench.REFERENCE, "input_tokens": 10, "output_tokens": 10,
            "estimated_microusd": 8, "reserved_microusd": bench.DEFAULT_CAMPAIGN.extractor.reservation,
            "request_sha256": bench.json_digest(bench.request_payload(instruction, packet)),
            "response_sha256": bench.json_digest(response),
        })

    with tempfile.TemporaryDirectory() as work:
        for repeat in (1, 2):
            for fixture in bench.FIXTURES:
                name = f"{repeat}-{fixture}"
                folder = Path(work).resolve() / name
                folder.mkdir()
                packet, resolver, *_ = bench.collect_source(folder, fixture)
                source = packet["files"][0]
                scenario = {"path": source["path"], "start_line": 1, "end_line": 1,
                            "given": "Mock", "when": "Mock", "then": "Mock", "status": 200}
                raw = {"scenarios": [scenario] * 3}
                frozen = bench.freeze_predictions(raw, resolver)
                bench.write_json(destination / f"{name}-predictions.json", frozen)
                add("extract", fixture, repeat, bench.EXTRACT, packet, raw)
                fixtures[name] = packet, frozen
    for fixture in ("a", "b"):
        name = f"1-{fixture}"
        packet, frozen = fixtures[name]
        response = {"decisions": [decision(0), decision(1), BAD_B if fixture == "b" else decision(2)]}
        bench.write_json(destination / f"{name}-review.json", response)
        gold = bench.read_json(bench.ROOT / "tests" / "golden" / f"{fixture}.json")
        add("review", fixture, 1, bench.LEGACY_REVIEW, packet | {
            "predictions": frozen, "gold": gold,
        }, response)
    bench.write_json(destination / "usage.json", records)


class ReviewRecoveryTests(unittest.TestCase):
    def test_strict_schema_and_invalid_rows(self):
        from jsonschema import Draft202012Validator

        gold = {"G1": {}, "G2": {}}
        schema = Draft202012Validator(bench.review_schema(range(3), gold))
        self.assertTrue(schema.is_valid({"decisions": [decision(2, "match", "G1")]}))
        for invalid in (BAD_B, decision(2, "match", "alien"), decision(2, "unsupported", "G1")):
            self.assertFalse(schema.is_valid({"decisions": [invalid]}))
        kept, issues = bench.inspect_review(
            {"decisions": [decision(0, "match", "G1"), decision(1, "match", "G1"), BAD_B,
                           decision(2, "match", "nope")]}, range(3), gold,
        )
        self.assertFalse(kept)
        self.assertEqual(
            {issue["code"] for issue in issues},
            {"match_missing_gold_id", "unknown_gold_id", "duplicate_prediction", "duplicate_gold_id"},
        )

    def test_resume_legacy_eight_calls_repairs_only_prediction_two(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work).resolve()
            seed_legacy(folder)

            def respond(payload):
                self.assertEqual(payload["response_format"]["type"], "json_schema")
                packet = json.loads(payload["messages"][1]["content"])
                if "correction_indices" in packet:
                    self.assertEqual(packet["correction_indices"], [2])
                    self.assertEqual(packet["prior_review"]["decisions"][2], BAD_B)
                    return {"decisions": [decision(2, "supported-extra")]}
                return {"decisions": [decision(index) for index in range(3)]}

            transport = FakeTransport(respond)
            client = bench.MeteredAPI("fake", folder / "usage.json")
            client.client = transport
            with patch("sys.stderr", new_callable=io.StringIO) as stderr:
                result = bench.evaluate(folder, client)
            self.assertIn("b/1 review", stderr.getvalue())
            self.assertIn("match_missing_gold_id", stderr.getvalue())
            self.assertEqual(result["aggregate"]["emitted"], 18)
            self.assertEqual(result["aggregate"]["matched"], 0)
            self.assertFalse(result["passed_measurement_gate"])
            self.assertEqual(len(transport.payloads), 5)
            self.assertEqual(len(client.calls), 13)
            self.assertEqual(bench.read_json(folder / "1-b-review.json")["decisions"][2], BAD_B)

            no_network = bench.MeteredAPI(None, folder / "usage.json")
            no_network.client = FakeTransport(lambda _: self.fail("Unexpected API call on resume"))
            with patch("sys.stderr", new_callable=io.StringIO):
                repeated = bench.evaluate(folder, no_network)
            self.assertEqual(repeated["aggregate"], result["aggregate"])
            self.assertEqual(len(no_network.calls), 13)

    def test_altered_legacy_prediction_stops_before_new_calls(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work).resolve()
            seed_legacy(folder)
            path = folder / "1-a-predictions.json"
            predictions = bench.read_json(path)
            predictions[0]["scenario"]["then"] = "Tampered"
            bench.write_json(path, predictions)
            client = bench.MeteredAPI(None, folder / "usage.json")
            with self.assertRaisesRegex(bench.EvaluationError, "a/1 extract: response digest"):
                bench.evaluate(folder, client)

    def test_response_checkpoint_recovers_interrupted_ledger_update(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work).resolve()
            ledger = folder / "usage.json"
            client = bench.MeteredAPI("fake", ledger)
            response = {"scenarios": []}
            transport = FakeTransport(lambda _: response)
            client.client = transport
            write = bench.write_json

            def interrupt(path, data, **kwargs):
                if path == ledger and data[0]["status"] == "complete":
                    raise OSError("interrupted")
                write(path, data, **kwargs)

            with patch.object(bench, "write_json", side_effect=interrupt), self.assertRaises(OSError):
                client.request("extract", "a", 1, bench.EXTRACT, {"files": []})
            resumed = bench.MeteredAPI(None, ledger)
            self.assertEqual(resumed.request("extract", "a", 1, bench.EXTRACT, {"files": []}), response)
            self.assertEqual(resumed.calls[0]["status"], "complete")
            self.assertEqual(len(transport.payloads), 1)

    def test_second_invalid_review_stops_with_diagnostics_and_never_rebills(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work).resolve()
            seed_legacy(folder)
            client = bench.MeteredAPI("fake", folder / "usage.json")
            transport = FakeTransport(lambda _: {"decisions": [BAD_B]})
            client.client = transport
            with patch("sys.stderr", new_callable=io.StringIO), self.assertRaisesRegex(
                bench.EvaluationError, "b/1 review-repair .*match_missing_gold_id",
            ):
                bench.evaluate(folder, client)
            self.assertEqual(len(client.calls), 9)
            self.assertEqual(transport.payloads[0]["model"], bench.REFERENCE)
            diagnostics = bench.read_json(folder / "1-b-repair-diagnostics.json")
            self.assertEqual(diagnostics["issues"][0]["prediction"], 2)

            resumed = bench.MeteredAPI(None, folder / "usage.json")
            resumed.client = FakeTransport(lambda _: self.fail("Unexpected API retry"))
            with patch("sys.stderr", new_callable=io.StringIO), self.assertRaisesRegex(
                bench.EvaluationError, "limit reached",
            ):
                bench.evaluate(folder, resumed)
            self.assertEqual(len(resumed.calls), 9)

    def test_unknown_golden_and_double_match_count_neither(self):
        gold = {"requirements": [{
            "id": "G1", "http_status": 403, "evidence": {"path": "a.py", "lines": [1, 1]},
        }]}
        predictions = [{"evidence": {"id": "ev"}, "scenario": {
            "status": 403, "path": "a.py", "start_line": 1, "end_line": 1,
        }}] * 2
        for other, code in (("G1", "duplicate_gold_id"), ("missing", "unknown_gold_id")):
            with self.subTest(other=other), self.assertRaisesRegex(bench.EvaluationError, code):
                bench.score(predictions, gold, {
                    "decisions": [decision(0, "match", "G1"), decision(1, "match", other)],
                }, [], fixture="a", repeat=2)
        result = bench.score(predictions, gold, {
            "decisions": [decision(0, "match", "G1"), decision(1, "unsupported")],
        }, [])
        self.assertEqual(result["matched"], 1)
        self.assertEqual(result["emitted"], 2)
        self.assertEqual(result["precision"], 0.5)

    def test_uncertain_reservation_with_no_response_cannot_be_resent(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work).resolve()
            ledger = folder / "usage.json"
            client = bench.MeteredAPI("fake", ledger)
            client.client = FakeTransport(lambda _: (_ for _ in ()).throw(InterruptedError()))
            with self.assertRaises(InterruptedError):
                client.request("extract", "a", 1, bench.EXTRACT, {"files": []})
            resumed = bench.MeteredAPI("fake", ledger)
            resumed.client = FakeTransport(lambda _: self.fail("Unexpected rebilling"))
            with self.assertRaisesRegex(bench.EvaluationError, "no verifiable response"):
                resumed.request("extract", "a", 1, bench.EXTRACT, {"files": []})
