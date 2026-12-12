"""Versioned JSON artifacts and reference integrity checks."""

import hashlib
import json
from importlib.resources import files

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError


class ArtifactError(ValueError):
    """The artifact bundle cannot be accepted."""


def canonical_hash(value):
    data = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def stable_id(namespace, key):
    """Derive a stable identifier from a caller-owned canonical key."""
    return f"{namespace}-{canonical_hash(key)}"


_SCHEMA = json.loads(files("bsa").joinpath("schemas/artifacts-v1.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(_SCHEMA)
_VALIDATOR = Draft202012Validator(_SCHEMA)


def _require_refs(owner, references, valid_ids):
    if set(references) - valid_ids:
        raise ArtifactError(f"{owner} has unresolved references")


def validate_bundle(bundle):
    """Reject malformed records, duplicate IDs and invalid local references."""
    try:
        _VALIDATOR.validate(bundle)
    except ValidationError as error:
        location = "/".join(str(part) for part in error.absolute_path)
        raise ArtifactError(f"Schema validation failed at {location or '<root>'}") from None

    identifiers = set()
    indexed = {}
    for kind in ("evidence", "claims", "requirements", "tasks"):
        indexed[kind] = set()
        for item in bundle[kind]:
            for record in (item, *item.get("scenarios", ())):
                identifier = record["id"]
                if identifier in identifiers:
                    raise ArtifactError(f"Duplicate identifier: {identifier}")
                identifiers.add(identifier)
            indexed[kind].add(item["id"])

    source_commit = bundle["manifest"]["source_commit"]
    for evidence in bundle["evidence"]:
        if evidence["commit"] != source_commit or evidence["end_line"] < evidence["start_line"]:
            raise ArtifactError(f"Inconsistent evidence: {evidence['id']}")
    for claim in bundle["claims"]:
        references = claim["evidence_ids"] + claim["contrary_evidence_ids"]
        _require_refs(claim["id"], references, indexed["evidence"])
        if claim["status"] in {"observed", "verified", "contradicted"} and not claim["evidence_ids"]:
            raise ArtifactError(f"Missing evidence: {claim['id']}")
        if claim["status"] == "contradicted" and not claim["contrary_evidence_ids"]:
            raise ArtifactError(f"Missing contrary evidence: {claim['id']}")
    for requirement in bundle["requirements"]:
        _require_refs(requirement["id"], requirement["claim_ids"], indexed["claims"])
        for scenario in requirement["scenarios"]:
            _require_refs(scenario["id"], scenario["evidence_ids"], indexed["evidence"])
    for task in bundle["tasks"]:
        _require_refs(task["id"], task["dependencies"], indexed["tasks"])
        if task["id"] in task["dependencies"]:
            raise ArtifactError(f"Self dependency: {task['id']}")
        if task["status"] == "validated" and task["output_hash"] is None:
            raise ArtifactError(f"Validated task has no output hash: {task['id']}")
