"""Propose reanalysis of an existing run after a local Git revision change."""

import json

from bsa.artifacts import ArtifactError, validate_bundle
from bsa.audit import audit_requirements
from bsa.evidence import EvidenceResolver
from bsa.inventory import exclusion, tree_entries
from bsa.snapshot import nonsymlink_path, read_run, snapshot


def plan_refresh(run, ref):
    target, source, manifest = read_run(run)
    _, commit = snapshot(source, ref)
    before = manifest["source_commit"]
    path = nonsymlink_path(target / "extraction.json")
    extracted = json.loads(path.read_text(encoding="utf-8"))
    validate_bundle(extracted)
    if extracted["manifest"] != manifest:
        raise ArtifactError("Extraction belongs to a different run")
    audit_path = nonsymlink_path(target / "audit.json")
    if audit_path.is_file():
        saved = json.loads(audit_path.read_text(encoding="utf-8"))
        recomputed = audit_requirements(source, manifest, extracted, saved["decisions"])
        if recomputed != saved:
            raise ArtifactError("Audit differs from the original extraction or snapshot")
        bundle = recomputed["bundle"]
    else:
        bundle = extracted
    patterns = manifest["exclusions"]
    old = EvidenceResolver(source, before, patterns)
    new = {entry["path"]: entry for entry in tree_entries(source, commit)}

    def eligible(entries):
        return {key: entry for key, entry in entries.items() if not exclusion(entry, patterns)}

    old_scope, new_scope = eligible(old.entries), eligible(new)
    changed = {
        path for path in old_scope.keys() | new_scope.keys()
        if old_scope.get(path) != new_scope.get(path)
    }
    evidence = {}
    for item in bundle["evidence"]:
        old.verify(item)
        if item["path"] in changed:
            evidence[item["id"]] = {
                "path": item["path"], "symbol": item.get("symbol"),
                "reason": "blob-changed" if item["path"] in new_scope else "removed-or-excluded",
            }
    claims = sorted(
        row["id"] for row in bundle["claims"]
        if evidence.keys() & set(row["evidence_ids"] + row["contrary_evidence_ids"])
    )
    requirements = [
        row for row in bundle["requirements"]
        if set(claims) & set(row["claim_ids"]) or any(
            evidence.keys() & set(scenario["evidence_ids"]) for scenario in row["scenarios"]
        )
    ]
    return {
        "source_commit": before, "target_commit": commit, "changed_paths": sorted(changed),
        "invalidated_evidence": evidence, "invalidated_claims": claims,
        "invalidated_requirements": sorted(row["id"] for row in requirements),
        "capabilities_to_review": sorted({row["capability_id"] for row in requirements}),
    }
