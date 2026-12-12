"""Validate a host-proposed domain map against the pinned source."""

from bsa.artifacts import ArtifactError, stable_id
from bsa.evidence import EvidenceResolver


def _label(value, field):
    if not isinstance(value, str) or not value.strip() or len(value) > 160:
        raise ArtifactError(f"Domain field {field} must have bounded text")
    return " ".join(value.split())


def _list(value, field):
    if not isinstance(value, list) or not value or len(value) > 50:
        raise ArtifactError(f"Domain field {field} must have a bounded list")
    return value


def build_domain_map(source, manifest, proposals):
    resolver = EvidenceResolver(source, manifest["source_commit"], manifest["exclusions"])
    capabilities = {}
    evidence = {}
    for item in _list(proposals, "capabilities"):
        fields = {"name", "actors", "responsibility", "glossary", "dependencies", "anchor"}
        if not isinstance(item, dict) or set(item) != fields:
            raise ArtifactError("Invalid domain proposal fields")
        name = _label(item["name"], "name")
        key = name.casefold()
        if key in capabilities:
            raise ArtifactError("Duplicate domain capability")
        anchor = item["anchor"]
        if not isinstance(anchor, dict) or set(anchor) != {"path", "start_line", "end_line"}:
            raise ArtifactError("Invalid domain anchor")
        path = _label(anchor["path"], "path")
        proof = resolver.reference(path, anchor["start_line"], anchor["end_line"], "implementation")
        evidence[proof["id"]] = proof
        glossary = item["glossary"]
        if not isinstance(glossary, dict) or not glossary or len(glossary) > 50:
            raise ArtifactError("Invalid glossary")
        if not isinstance(item["dependencies"], list) or len(item["dependencies"]) > 50:
            raise ArtifactError("Invalid dependencies")
        capabilities[key] = {
            "id": stable_id("cap", key), "name": name, "boundary_status": "hypothesis",
            "actors": [_label(actor, "actor") for actor in _list(item["actors"], "actors")],
            "responsibility": _label(item["responsibility"], "responsibility"),
            "glossary": {_label(term, "term"): _label(description, "definition")
                         for term, description in glossary.items()},
            "dependencies": [_label(dependency, "dependency").casefold()
                             for dependency in item["dependencies"]],
            "evidence_ids": [proof["id"]],
        }

    for key, capability in capabilities.items():
        resolved = []
        for dependency in capability["dependencies"]:
            if dependency == key or dependency not in capabilities:
                raise ArtifactError("Unknown or self-referential capability dependency")
            resolved.append(capabilities[dependency]["id"])
        capability["dependencies"] = sorted(set(resolved))
    return {
        "source_commit": manifest["source_commit"], "status": "proposed",
        "capabilities": [capabilities[key] for key in sorted(capabilities)],
        "evidence": [evidence[key] for key in sorted(evidence)],
    }
