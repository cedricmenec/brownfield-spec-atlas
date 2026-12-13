"""Independent audit decisions and fail-closed eligibility checks."""

from copy import deepcopy

from bsa.artifacts import ArtifactError, canonical_hash, validate_bundle
from bsa.evidence import EvidenceResolver
from bsa.inventory import read_text_blob


def audit_requirements(source, manifest, extracted, decisions):
    validate_bundle(extracted)
    if extracted["manifest"] != manifest:
        raise ArtifactError("Extraction belongs to a different run")
    if not isinstance(decisions, list):
        raise ArtifactError("Expected an audit decision list")
    result = deepcopy(extracted)
    resolver = EvidenceResolver(source, manifest["source_commit"], manifest["exclusions"])
    evidence = {item["id"]: item for item in result["evidence"]}
    for item in evidence.values():
        resolver.verify(item)
    claims = {item["id"]: item for item in result["claims"]}
    requirements = {item["id"]: item for item in result["requirements"]}
    by_id = {}
    for entry in decisions:
        if not isinstance(entry, dict) or set(entry) != {
            "requirement_id", "outcome", "reason", "counterexamples",
        }:
            raise ArtifactError("Invalid audit decision")
        identifier = entry["requirement_id"]
        if not isinstance(identifier, str) or identifier not in requirements or identifier in by_id:
            raise ArtifactError("Unexpected or duplicate audit requirement ID")
        outcome = entry["outcome"]
        reason = entry["reason"]
        counterexamples = entry["counterexamples"]
        if (
            outcome not in ("supported", "question", "contradicted")
            or not isinstance(reason, str) or not reason.strip() or len(reason) > 1024
            or not isinstance(counterexamples, list) or len(counterexamples) > 50
            or (outcome == "contradicted") != bool(counterexamples)
        ):
            raise ArtifactError("Malformed audit outcome")
        refs = []
        for anchor in counterexamples:
            if not isinstance(anchor, dict) or set(anchor) != {"path", "start_line", "end_line"}:
                raise ArtifactError("Invalid counterexample anchor")
            if not isinstance(anchor["path"], str):
                raise ArtifactError("Invalid counterexample path")
            proof = resolver.reference(
                anchor["path"], anchor["start_line"], anchor["end_line"], "test",
            )
            evidence[proof["id"]] = proof
            refs.append(proof["id"])
        by_id[identifier] = (outcome, reason, sorted(set(refs)))

    questions = []
    for identifier, requirement in requirements.items():
        outcome, reason, refs = by_id.get(identifier, ("question", "Independent review pending", []))
        linked_claims = [claims[ref] for ref in requirement["claim_ids"]]
        support = {ref for claim in linked_claims for ref in claim["evidence_ids"]}
        support.update(ref for scenario in requirement["scenarios"] for ref in scenario["evidence_ids"])
        if outcome == "supported" and any(_comment_only(resolver, evidence[ref]) for ref in support):
            outcome, reason = "question", "Comment-only evidence requires implementation support"
        if outcome == "contradicted":
            for claim in linked_claims:
                claim["status"] = "contradicted"
                claim["contrary_evidence_ids"] = sorted(set(claim["contrary_evidence_ids"] + refs))
        requirement["export_status"] = "eligible" if outcome == "supported" else "excluded"
        if outcome != "supported":
            questions.append({"requirement_id": identifier, "status": outcome, "question": reason})
    result["evidence"] = list(evidence.values())
    validate_bundle(result)
    return {
        "input_hash": canonical_hash(extracted), "bundle": result,
        "decisions": decisions, "questions": questions,
    }


def _comment_only(resolver, evidence):
    path = evidence["path"]
    text, reason = read_text_blob(resolver.source, resolver.entries[path])
    if reason:
        raise ArtifactError("Audit evidence is no longer readable")
    lines = text.split("\n")[evidence["start_line"] - 1:evidence["end_line"]]
    return all(not line.strip() or line.lstrip().startswith(("#", "//", "/*", "*"))
               for line in lines)
