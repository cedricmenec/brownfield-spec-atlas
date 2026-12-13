"""Stage, validate and publish reviewed candidate files."""

import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from bsa.artifacts import ArtifactError
from bsa.audit import audit_requirements
from bsa.budget import usage_report
from bsa.evidence import EvidenceResolver
from bsa.openspec import require_validator, run_validator
from bsa.output import write_json
from bsa.render import inline, render_candidates
from bsa.security import require_screened
from bsa.snapshot import is_redirected, nonsymlink_path, read_run


def _load(target, file):
    return json.loads(nonsymlink_path(target / file).read_text(encoding="utf-8"))


def _markdown(root, name, heading, lines):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {heading}\n\n" + "\n".join(lines) + "\n", encoding="utf-8")


def _validate_openspec(root, executable):
    command = require_validator(executable)
    try:
        run_validator(command, "validate", "--specs", "--strict", cwd=root)
    except (OSError, subprocess.SubprocessError) as error:
        raise ArtifactError("Generated candidate did not pass strict OpenSpec validation") from error


def reviewed_audit(target, source, manifest):
    extracted = _load(target, "extraction.json")
    saved = _load(target, "audit.json")
    audited = audit_requirements(source, manifest, extracted, saved["decisions"])
    if audited != saved:
        raise ArtifactError("Audit differs from the current extraction or source")
    return extracted, audited


def candidate_document(spec):
    return spec.replace("- Evidence: ", "- [Evidence index](../../../docs/discovery/evidence-index.md): ")


def publish(run, openspec):
    target, source, manifest = read_run(run)
    destination = target / "candidate"
    if destination.exists() or is_redirected(destination):
        raise ArtifactError("Candidate destination already exists")
    extracted, audited = reviewed_audit(target, source, manifest)
    bundle = audited["bundle"]
    documents = render_candidates(bundle)
    if not documents:
        raise ArtifactError("No eligible candidate requirements")

    architecture = _load(target, "architecture.json")
    domain = _load(target, "domain-map.json")
    inventory = _load(target, "inventory.json")
    ledger = _load(target, "scope-ledger.json")
    metadata = [architecture, domain, inventory, ledger]
    for item in [*metadata, audited, extracted]:
        require_screened(item)
    if any(item["source_commit"] != manifest["source_commit"] for item in metadata):
        raise ArtifactError("Publication artifacts identify different snapshots")
    evidence = {}
    resolver = EvidenceResolver(source, manifest["source_commit"], manifest["exclusions"])
    for collection in (bundle, architecture, domain):
        for item in collection["evidence"]:
            resolver.verify(item)
            evidence[item["id"]] = item

    with TemporaryDirectory(prefix=".publish-", dir=target) as staging:
        root = Path(staging) / "candidate"
        for capability, spec in documents.items():
            path = root / "openspec" / "specs" / capability / "spec.md"
            path.parent.mkdir(parents=True)
            path.write_text(candidate_document(spec), encoding="utf-8")
        _markdown(root, "docs/discovery/evidence-index.md", "Evidence index", [
            f"- `{identifier}` · {inline(item['path'])} · lines "
            f"{item['start_line']}–{item['end_line']} · `{item['commit']}`"
            for identifier, item in sorted(evidence.items())
        ])
        _markdown(root, "docs/architecture/overview.md", "Architecture overview", [
            "The diagram shows source snapshot membership.", "", "```mermaid",
            architecture["diagram_mermaid"], "```",
        ])
        _markdown(root, "docs/architecture/components.md", "Components", [
            f"- {item['diagram_node']} · {inline(item['path'])} · {item['language']}"
            for item in architecture["components"]
        ])
        for name in ("context", "data", "integrations", "deployment"):
            view = architecture["views"][name]
            _markdown(root, f"docs/architecture/{name}.md", name.capitalize(), [
                f"Status is {view['status']}.", "",
                *(f"- {inline(path)}" for path in view["candidate_paths"]),
            ])
        _markdown(root, "docs/domain/capability-map.md", "Capabilities", [
            f"- {inline(item['name'])} · {inline(item['responsibility'])}"
            for item in domain["capabilities"]
        ])
        _markdown(root, "docs/domain/domain-map.md", "Proposed domains", [
            f"- {inline(item['name'])} · {item['boundary_status']} · actors "
            f"{', '.join(inline(actor) for actor in item['actors'])}"
            for item in domain["capabilities"]
        ])
        _markdown(root, "docs/domain/glossary.md", "Glossary", [
            f"- {inline(term)} · {inline(definition)}"
            for item in domain["capabilities"] for term, definition in item["glossary"].items()
        ])
        _markdown(root, "docs/domain/workflows.md", "Workflows", [
            f"- {inline(item['title'])} · {item['export_status']}"
            for item in bundle["requirements"]
        ])
        _markdown(root, "docs/discovery/open-questions.md", "Open questions", [
            f"- {item['requirement_id']} · {inline(item['question'])}"
            for item in audited["questions"]
        ])
        _markdown(root, "docs/discovery/coverage.md", "Coverage", [
            f"- {inline(unit['path'])} · {unit['status']} · {inline(unit['reason'])}"
            for unit in ledger["units"]
        ])
        report = {
            "source_commit": manifest["source_commit"], "status": "partial",
            "tracked": inventory["tracked"], "eligible": inventory["eligible"],
            "excluded": inventory["excluded"], "documents": len(documents),
            "questions": len(audited["questions"]), "usage": usage_report(target),
        }
        write_json(root / "report.json", report)
        _validate_openspec(root, openspec)
        if destination.exists() or is_redirected(destination):
            raise ArtifactError("Candidate destination already exists")
        root.rename(destination)
    return report
