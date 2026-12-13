"""Resolve evidence ranges against immutable, eligible Git blobs."""

import hashlib
from pathlib import PurePosixPath

from bsa.artifacts import ArtifactError, stable_id
from bsa.inventory import exclusion, read_text_blob, tree_entries


class EvidenceResolver:
    def __init__(self, source, commit, exclusions=()):
        self.source = source
        self.commit = commit
        self.exclusions = exclusions
        self.entries = {entry["path"]: entry for entry in tree_entries(source, commit)}

    def reference(self, path, start, end, kind, symbol=None):
        reference, _ = self._resolve(path, start, end, kind, symbol)
        return reference

    def excerpt(self, path, start, end):
        """Return a bounded, screened slice explicitly marked as untrusted."""
        if type(start) is not int or type(end) is not int or end - start >= 120:
            raise ArtifactError("Excerpt line limit exceeded")
        evidence, excerpt = self._resolve(path, start, end, "implementation", None)
        if len(excerpt.encode("utf-8")) > 16 * 1024:
            raise ArtifactError("Excerpt byte limit exceeded")
        return {"trust": "untrusted-source-data", "evidence": evidence, "text": excerpt}

    def _resolve(self, path, start, end, kind, symbol):
        canonical = PurePosixPath(path)
        if canonical.is_absolute() or ".." in canonical.parts or canonical.as_posix() != path:
            raise ArtifactError("Invalid evidence path")
        entry = self.entries.get(path)
        if entry is None or exclusion(entry, self.exclusions):
            raise ArtifactError("Evidence path is absent or out of scope")
        text, reason = read_text_blob(self.source, entry)
        if reason:
            raise ArtifactError("Evidence is not eligible text")
        lines = text.split("\n")
        if lines[-1] == "":
            lines.pop()
        if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
            raise ArtifactError("Evidence line range is out of bounds")
        # Retain exact LF/CRLF bytes, including the final LF when present.
        excerpt = "\n".join(lines[start - 1:end])
        if end < len(lines) or text.endswith("\n"):
            excerpt += "\n"
        excerpt_hash = hashlib.sha256(excerpt.encode("utf-8")).hexdigest()
        identity = [self.commit, path, start, end, entry["blob_hash"], excerpt_hash, kind, symbol]
        evidence = {
            "id": stable_id("ev", identity), "commit": self.commit, "path": path,
            "start_line": start, "end_line": end, "blob_hash": entry["blob_hash"],
            "excerpt_hash": excerpt_hash, "kind": kind,
        }
        if symbol is not None:
            evidence["symbol"] = symbol
        return evidence, excerpt

    def verify(self, evidence):
        if evidence["commit"] != self.commit:
            raise ArtifactError("Evidence commit mismatch")
        expected = self.reference(
            evidence["path"], evidence["start_line"], evidence["end_line"],
            evidence["kind"], evidence.get("symbol"),
        )
        if evidence != expected:
            raise ArtifactError("Evidence ID, blob or excerpt hash mismatch")
