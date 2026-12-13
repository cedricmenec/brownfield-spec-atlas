"""Render audited data into candidate OpenSpec Markdown."""

import re
from collections import defaultdict

from bsa.artifacts import ArtifactError, validate_bundle

EXPORTABLE = {"observed", "verified"}


def inline(text):
    """Keep host-supplied strings inside their Markdown field."""
    text = " ".join(text.split())
    if not text:
        raise ArtifactError("Empty candidate field")
    return re.sub(r"([\\`*_{}<>\[\]#|])", r"\\\1", text)


def render_candidates(bundle):
    """Return candidate spec documents keyed by capability ID."""
    validate_bundle(bundle)
    claims = {claim["id"]: claim for claim in bundle["claims"]}
    by_capability = defaultdict(list)
    for requirement in bundle["requirements"]:
        if requirement["export_status"] != "eligible":
            continue
        if any(claims[ref]["status"] not in EXPORTABLE for ref in requirement["claim_ids"]):
            continue
        by_capability[requirement["capability_id"]].append(requirement)

    documents = {}
    for capability, requirements in sorted(by_capability.items()):
        lines = [
            f"# {capability}", "", "## Purpose",
            "Candidate baseline derived from evidence at the pinned source revision.", "",
            "## Requirements", "",
        ]
        for requirement in sorted(requirements, key=lambda item: item["id"]):
            lines.extend([
                f"### Requirement: {inline(requirement['title'])} ({requirement['id']})", "",
                f"The analyzed system SHALL {inline(requirement['behavior'])}", "",
            ])
            for scenario in sorted(requirement["scenarios"], key=lambda item: item["id"]):
                lines.extend([f"#### Scenario: {scenario['id']}", ""])
                lines.extend(f"- **GIVEN** {inline(given)}" for given in scenario["given"])
                lines.append(f"- **WHEN** {inline(scenario['when'])}")
                lines.extend(f"- **THEN** {inline(then)}" for then in scenario["then"])
                lines.append(f"- Evidence: {', '.join(scenario['evidence_ids'])}")
                lines.append("")
        documents[capability] = "\n".join(lines)
    return documents
