"""Convert host-supplied behavior observations into reviewable requirements."""

from bsa.artifacts import ArtifactError, stable_id, validate_bundle
from bsa.evidence import EvidenceResolver


def _fields(item, expected, label):
    if not isinstance(item, dict) or set(item) != expected:
        raise ArtifactError(f"Invalid {label} fields")


def _batch(items, label):
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        raise ArtifactError(f"Expected a bounded nonempty {label} list")
    return items


def _text(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 1024:
        raise ArtifactError("Expected bounded behavior text")
    return " ".join(value.split())


def _scenario(raw, resolver, requirement_id, evidence):
    _fields(raw, {"given", "when", "then", "type", "anchor"}, "scenario")
    anchor = raw["anchor"]
    _fields(anchor, {"path", "start_line", "end_line"}, "scenario anchor")
    if not isinstance(anchor["path"], str):
        raise ArtifactError("Invalid scenario path")
    proof = resolver.reference(
        anchor["path"], anchor["start_line"], anchor["end_line"], "implementation",
    )
    evidence[proof["id"]] = proof
    scenario = {
        "given": [_text(part) for part in _batch(raw["given"], "given")],
        "when": _text(raw["when"]),
        "then": [_text(part) for part in _batch(raw["then"], "then")],
        "type": raw["type"],
        "evidence_ids": [proof["id"]],
    }
    return {"id": stable_id("scenario", [requirement_id, scenario]), **scenario}


def extract_requirements(source, manifest, domain, observations):
    if domain["source_commit"] != manifest["source_commit"]:
        raise ArtifactError("Domain snapshot mismatch")
    capabilities = {item["id"] for item in domain["capabilities"]}
    resolver = EvidenceResolver(source, manifest["source_commit"], manifest["exclusions"])
    evidence = {}
    requirements = []
    claims = []
    for item in _batch(observations, "observation"):
        _fields(item, {"capability_id", "title", "behavior", "scenarios"}, "observation")
        capability_id = item["capability_id"]
        if not isinstance(capability_id, str) or capability_id not in capabilities:
            raise ArtifactError("Unknown observation capability")
        behavior = _text(item["behavior"])
        requirement_id = stable_id("req", [capability_id, behavior.casefold()])
        scenarios = [
            _scenario(raw, resolver, requirement_id, evidence)
            for raw in _batch(item["scenarios"], "scenario")
        ]
        references = sorted({ref for scenario in scenarios for ref in scenario["evidence_ids"]})
        claim_id = stable_id("claim", [requirement_id, references])
        claims.append({
            "id": claim_id, "scope_id": capability_id, "statement": behavior,
            "category": "rule", "status": "observed", "evidence_ids": references,
            "contrary_evidence_ids": [],
        })
        requirements.append({
            "id": requirement_id, "capability_id": capability_id, "title": _text(item["title"]),
            "behavior": behavior, "claim_ids": [claim_id], "scenarios": scenarios,
            "export_status": "pending",
        })

    result = {
        "manifest": manifest, "evidence": list(evidence.values()),
        "claims": claims, "requirements": requirements, "tasks": [],
    }
    validate_bundle(result)
    return result
