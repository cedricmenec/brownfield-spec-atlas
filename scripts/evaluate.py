"""Measure reference corpus replay and a lexical baseline without provider calls."""

import argparse
import hashlib
import json
import re
import tempfile
import time
from pathlib import Path

from demo import ROOT, fixture_snapshot

from bsa.architecture import architecture
from bsa.audit import audit_requirements
from bsa.cli import initialize
from bsa.domain import build_domain_map
from bsa.evidence import EvidenceResolver
from bsa.extraction import extract_requirements
from bsa.inventory import inventory, read_text_blob
from bsa.output import write_json
from bsa.publish import publish

RETURN_STATUS = re.compile(r"\breturn (\d{3})\b")


def ratio(count, total):
    return count / total if total else None


def digest(root):
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in root.rglob("*") if path.is_file()}


def evaluate(fixture, prepared, openspec):
    filename, rows = prepared
    with tempfile.TemporaryDirectory(prefix="bsa-eval-") as directory:
        root = Path(directory).resolve()
        source = fixture_snapshot(root, fixture)
        before = digest(source)
        started = time.perf_counter()
        run = root / "run"
        manifest = initialize(source, "HEAD", run, [])
        commit = manifest["source_commit"]
        summary, ledger = inventory(source, commit, [])
        resolver = EvidenceResolver(source, commit)
        shape = architecture(source, manifest)
        first = {
            "path": filename, "start_line": rows[0][4], "end_line": rows[0][5],
        }
        domain = build_domain_map(source, manifest, [{
            "name": f"{fixture} behavior", "actors": ["Caller"], "responsibility": "Handle requests",
            "glossary": {"Request": "An operation requested by a caller"}, "dependencies": [],
            "anchor": first,
        }])
        capability = domain["capabilities"][0]["id"]
        proposals = [{
            "capability_id": capability, "title": title, "behavior": title.lower(),
            "scenarios": [{
                "given": [condition], "when": "the operation is requested", "then": [outcome],
                "type": variant, "anchor": {"path": filename, "start_line": start, "end_line": end},
            }],
        } for title, condition, outcome, variant, start, end in rows]
        extracted = extract_requirements(source, manifest, domain, proposals)
        audited = audit_requirements(source, manifest, extracted, [{
            "requirement_id": item["id"], "outcome": "supported",
            "reason": "Prepared synthetic replay decision", "counterexamples": [],
        } for item in extracted["requirements"]])
        for name, result in {
            "inventory": summary, "scope-ledger": ledger, "architecture": shape,
            "domain-map": domain, "extraction": extracted, "audit": audited,
        }.items():
            write_json(run / f"{name}.json", result)
        report = publish(run, openspec)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        if digest(source) != before:
            raise RuntimeError("Source changed during evaluation")

        golden = json.loads((ROOT / "tests" / "golden" / f"{fixture}.json").read_text())
        expected = {
            (item["scenario"], str(item["http_status"]), item["evidence"]["path"],
             *item["evidence"]["lines"])
            for item in golden["requirements"]
        }
        actual = set()
        evidence = {item["id"]: item for item in audited["bundle"]["evidence"]}
        for requirement in audited["bundle"]["requirements"]:
            if requirement["export_status"] != "eligible":
                continue
            for scenario in requirement["scenarios"]:
                proof = evidence[scenario["evidence_ids"][0]]
                actual.add((
                    scenario["given"][0], scenario["then"][0].removeprefix("return "), proof["path"],
                    proof["start_line"], proof["end_line"],
                ))
        statuses = []
        for unit in ledger["units"]:
            if unit["status"] == "ignored":
                continue
            # The fixed corpus consists of small text files. Keep the same scope as BSA.

            path = unit["path"]
            text, reason = read_text_blob(source, resolver.entries[path])
            if reason:
                raise RuntimeError("Unexpected baseline scope change")
            for number, line in enumerate(text.split("\n"), 1):
                statuses.extend((path, number, value) for value in RETURN_STATUS.findall(line))
        baseline_matches = {
            (path, number, value) for path, number, value in statuses
            if any(path == gold_path and start <= number <= end and value == status
                   for _, status, gold_path, start, end in expected)
        }
        lexical_gold = {
            item for item in expected
            if any(path == item[2] and item[3] <= number <= item[4] and value == item[1]
                   for path, number, value in statuses)
        }
        return {
            "fixture": fixture, "source_commit": commit, "time_ms": elapsed_ms, "gold": len(expected),
            "replay": {
                "emitted": len(actual), "correct": len(actual & expected),
                "precision": ratio(len(actual & expected), len(actual)),
                "recall": ratio(len(actual & expected), len(expected)),
                "evidence_resolved": len(evidence), "documents": report["documents"],
            },
            "baseline_lexical": {
                "emitted": len(statuses), "matches": len(baseline_matches),
                "precision_proxy": ratio(len(baseline_matches), len(statuses)),
                "recall_proxy": ratio(len(lexical_gold), len(expected)),
            },
            "coverage": {"tracked": summary["tracked"], "eligible": summary["eligible"],
                         "with_status": len(ledger["units"]), "semantic_complete": 0},
            "source_intact": True, "provider_calls": 0, "host_cost_micros": None,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openspec", default="openspec")
    parser.add_argument("--repeats", type=int, default=3, choices=range(1, 6))
    args = parser.parse_args()
    prepared = json.loads((ROOT / "benchmarks" / "prepared-observations.json").read_text())
    output = [evaluate(fixture, prepared[fixture], args.openspec)
              for _ in range(args.repeats) for fixture in ("a", "b", "holdout")]
    print(json.dumps(output, indent=2))
