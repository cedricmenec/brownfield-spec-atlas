import unittest

from bsa.artifacts import ArtifactError, canonical_hash, stable_id, validate_bundle


def valid_bundle():
    sha = "a" * 40
    digest = canonical_hash({"fixture": "demo"})
    return {
        "manifest": {
            "schema_version": 1, "run_id": "run-demo", "repo_id": "repo-demo",
            "source_commit": sha, "config_hash": digest, "versions": {"bsa": "0.1"},
            "exclusions": [],
        },
        "evidence": [{
            "id": "ev-demo", "commit": sha, "path": "demo.py", "start_line": 1,
            "end_line": 2, "blob_hash": sha, "kind": "implementation", "excerpt_hash": digest,
        }],
        "claims": [{
            "id": "claim-demo", "statement": "Returns success", "category": "rule",
            "status": "observed", "evidence_ids": ["ev-demo"], "contrary_evidence_ids": [],
            "scope_id": "scope-demo",
        }],
        "requirements": [{
            "id": "req-demo", "capability_id": "cap-demo", "title": "Handle success",
            "behavior": "Return success", "claim_ids": ["claim-demo"], "export_status": "pending",
            "scenarios": [{
                "id": "scenario-demo", "given": ["Valid input"], "when": "Processing",
                "then": ["Return success"], "type": "nominal", "evidence_ids": ["ev-demo"],
            }],
        }],
        "tasks": [{
            "id": "task-demo", "stage": "extract", "scope_id": "scope-demo", "dependencies": [],
            "input_hash": digest, "attempts": 0, "status": "pending", "output_hash": None,
        }],
    }


class ArtifactTests(unittest.TestCase):
    def test_valid_bundle_and_stable_ids(self):
        validate_bundle(valid_bundle())
        self.assertEqual(stable_id("ev", {"a": 1, "b": 2}), stable_id("ev", {"b": 2, "a": 1}))
        self.assertNotEqual(stable_id("ev", {"a": 1}), stable_id("ev", {"a": 2}))

    def test_rejects_bad_records(self):
        cases = [
            ("claims", {"evidence_ids": ["ev-missing"]}),
            ("claims", {"status": "approved"}),
            ("claims", {"status": "contradicted"}),
            ("claims", {"id": "ev-demo"}),
            ("evidence", {"start_line": 3}),
            ("evidence", {"commit": "b" * 40}),
            ("requirements", {"claim_ids": ["claim-missing"]}),
            ("tasks", {"dependencies": ["task-missing"]}),
            ("tasks", {"status": "validated"}),
        ]
        for collection, patch in cases:
            with self.subTest(collection=collection, patch=patch):
                bundle = valid_bundle()
                bundle[collection][0].update(patch)
                with self.assertRaises(ArtifactError):
                    validate_bundle(bundle)
