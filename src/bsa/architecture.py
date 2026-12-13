"""Evidence-linked architecture reconnaissance, without topology guesses."""

from bsa.evidence import EvidenceResolver
from bsa.recon import recognize


def architecture(source, manifest):
    recon = recognize(source, manifest)
    resolver = EvidenceResolver(source, manifest["source_commit"], manifest["exclusions"])
    components = []
    evidence = {}
    for component in recon["components"]:
        declarations = []
        for declaration in component["declarations"]:
            reference = resolver.reference(
                component["path"], declaration["line"], declaration["line"],
                "implementation", declaration["name"],
            )
            declarations.append(declaration | {"evidence_id": reference["id"]})
            evidence[reference["id"]] = reference
        components.append(component | {"declarations": declarations})

    views = {}
    for name in ("context", "data", "integrations", "deployment"):
        candidates = [
            entry["path"] for entry in components
            if entry["surface"] == {"data": "data", "deployment": "deployment"}.get(name)
        ]
        views[name] = {
            "status": "partial" if candidates else "unknown",
            "candidate_paths": candidates,
        }
    interfaces = [
        {"path": component["path"], **declaration}
        for component in components for declaration in component["declarations"]
    ]
    views["interfaces"] = {
        "status": "partial" if interfaces else "unknown", "declarations": interfaces,
    }
    diagram = ["flowchart TB", '  snapshot["Pinned source snapshot"]']
    for number, component in enumerate(components, 1):
        component["diagram_node"] = f"C{number}"
        diagram.append(f'  snapshot --> C{number}["Component {number}"]')
    return {
        "source_commit": recon["source_commit"], "status": "partial",
        "components": components, "views": views,
        "diagram_mermaid": "\n".join(diagram), "evidence": list(evidence.values()),
    }
