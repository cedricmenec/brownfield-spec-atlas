"""Keep authorized human decisions separate from static observations."""

import json
from datetime import UTC, datetime

from bsa.artifacts import ArtifactError, stable_id, validate_bundle
from bsa.evidence import EvidenceResolver
from bsa.locking import run_lock
from bsa.output import write_json
from bsa.security import require_screened
from bsa.snapshot import nonsymlink_path, read_run

ROLES = {"product-owner", "maintainer", "domain-owner"}
OUTCOMES = {"accepted", "rejected", "deferred"}
RESPONSE_FIELDS = {"author", "role", "question", "answer", "decision", "requirement_id", "evidence_ids"}


def _read_journal(path, commit):
    if not path.exists():
        return []
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ArtifactError("Invalid human decision journal")
    previous = None
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != RESPONSE_FIELDS | {
            "id", "previous", "source_commit", "date",
        }:
            raise ArtifactError("Invalid human decision journal entry")
        fields = {key: value for key, value in entry.items() if key != "id"}
        if (fields["previous"] != previous or fields["source_commit"] != commit
                or entry["id"] != stable_id("decision", fields)):
            raise ArtifactError("Invalid human decision journal chain")
        previous = entry["id"]
    return entries


def human_decisions(run):
    target, _, manifest = read_run(run)
    return _read_journal(nonsymlink_path(target / "human-decisions.json"), manifest["source_commit"])


def record_decision(run, response):
    require_screened(response)
    if not isinstance(response, dict) or set(response) != RESPONSE_FIELDS:
        raise ArtifactError("Invalid human decision fields")
    if response["role"] not in sorted(ROLES) or response["decision"] not in sorted(OUTCOMES):
        raise ArtifactError("Unknown decision role or choice")
    for field in ("author", "question", "answer", "requirement_id"):
        value = response[field]
        if not isinstance(value, str) or not value.strip() or len(value) > 1024:
            raise ArtifactError(f"Invalid decision field {field}")
    identifiers = response["evidence_ids"]
    if (not isinstance(identifiers, list) or not identifiers
            or any(not isinstance(key, str) for key in identifiers)
            or len(identifiers) != len(set(identifiers))):
        raise ArtifactError("A decision needs distinct evidence IDs")

    target, source, manifest = read_run(run)
    extracted = json.loads(nonsymlink_path(target / "extraction.json").read_text(encoding="utf-8"))
    validate_bundle(extracted)
    if extracted["manifest"] != manifest or not any(
        item["id"] == response["requirement_id"] for item in extracted["requirements"]
    ):
        raise ArtifactError("Decision requirement is absent from the source run")
    evidence = {item["id"]: item for item in extracted["evidence"]}
    resolver = EvidenceResolver(source, manifest["source_commit"], manifest["exclusions"])
    for identifier in identifiers:
        if identifier not in evidence:
            raise ArtifactError("Unknown decision evidence")
        resolver.verify(evidence[identifier])
    path = nonsymlink_path(target / "human-decisions.json")
    with run_lock(target / ".human-decisions.lock"):
        entries = _read_journal(path, manifest["source_commit"])
        data = response | {
            "date": datetime.now(UTC).isoformat(),
            "source_commit": manifest["source_commit"],
            "previous": entries[-1]["id"] if entries else None,
        }
        entry = {"id": stable_id("decision", data), **data}
        write_json(path, [*entries, entry])
    return entry
