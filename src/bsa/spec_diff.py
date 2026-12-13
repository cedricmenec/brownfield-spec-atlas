"""Compare reviewed OpenSpec candidates with a local, immutable baseline."""

from difflib import unified_diff
from pathlib import PurePosixPath

from bsa.artifacts import ArtifactError
from bsa.inventory import exclusion, read_text_blob, tree_entries
from bsa.publish import candidate_document, reviewed_audit
from bsa.render import render_candidates
from bsa.security import require_screened
from bsa.snapshot import read_run, snapshot


def compare_specs(run, base_ref):
    target, source, manifest = read_run(run)
    _, commit = snapshot(source, base_ref)
    _, audit = reviewed_audit(target, source, manifest)
    require_screened(audit)
    proposed = {
        f"openspec/specs/{capability}/spec.md": candidate_document(text)
        for capability, text in render_candidates(audit["bundle"]).items()
    }
    existing = {}
    for entry in tree_entries(source, commit):
        path = entry["path"]
        parts = PurePosixPath(path).parts
        if len(parts) != 4 or parts[:2] != ("openspec", "specs") or parts[3] != "spec.md":
            continue
        if exclusion(entry, manifest["exclusions"]) is not None:
            raise ArtifactError("Baseline contains an excluded OpenSpec document")
        text, reason = read_text_blob(source, entry)
        if reason is not None:
            raise ArtifactError(f"OpenSpec baseline cannot be compared: {reason}")
        existing[path] = text

    changes = []
    for path in sorted(existing.keys() | proposed.keys()):
        old = existing.get(path, "").splitlines()
        new = proposed.get(path, "").splitlines()
        if path not in existing:
            status = "added"
        elif path not in proposed:
            status = "missing-from-candidate"
        else:
            status = "conflict" if old != new else "unchanged"
        diff = unified_diff(
            old, new,
            fromfile=f"a/{path}" if path in existing else "/dev/null",
            tofile=f"b/{path}" if path in proposed else "/dev/null",
            lineterm="",
        )
        changes.append({"path": path, "status": status, "diff": list(diff)})
    return {"source_commit": manifest["source_commit"], "base_commit": commit, "changes": changes}
