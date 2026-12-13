"""Bounded Git/text reconnaissance for Python, JavaScript and TypeScript."""

import ast
import re
from pathlib import PurePosixPath

from bsa.inventory import exclusion, read_text_blob, surface, tree_entries

JS_EXPORT = re.compile(r"^export\s+(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\b")


def declarations(text, suffix):
    if suffix == ".py":
        try:
            module = ast.parse(text)
        except (SyntaxError, RecursionError, ValueError):
            return [], "python-parse-failed"
        return [
            {"name": node.name, "line": node.lineno}
            for node in module.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ], None
    if suffix in {".js", ".mjs", ".ts"}:
        symbols = []
        for number, line in enumerate(text.split("\n"), 1):
            match = JS_EXPORT.match(line)
            if match:
                symbols.append({"name": match.group(1), "line": number})
        return symbols, "text-only-declarations"
    return [], "language-coverage-unavailable"


LANGUAGES = {".py": "python", ".js": "javascript", ".mjs": "javascript", ".ts": "typescript"}


def recognize(source, manifest):
    components = []
    commit = manifest["source_commit"]
    for entry in tree_entries(source, commit):
        if exclusion(entry, manifest["exclusions"]) is not None:
            continue
        text, excluded = read_text_blob(source, entry)
        if excluded:
            continue
        path = entry["path"]
        suffix = PurePosixPath(path).suffix
        symbols, limitation = declarations(text, suffix)
        components.append({
            "path": path, "surface": surface(path),
            "language": LANGUAGES.get(suffix, "unknown"),
            "declarations": symbols, "limitation": limitation,
        })
    manifests = {}
    for component in components:
        if component["surface"] == "manifest":
            parent = PurePosixPath(component["path"]).parent
            manifests.setdefault(parent, []).append(component["path"])
    for component in components:
        component["package_manifests"] = next(
            (manifests[parent] for parent in PurePosixPath(component["path"]).parents if parent in manifests),
            [],
        )
    return {
        "source_commit": commit, "adapter": "git-text", "status": "partial",
        "reason": "Upstream static analyzer not enabled; see ADR-004",
        "components": components,
    }
