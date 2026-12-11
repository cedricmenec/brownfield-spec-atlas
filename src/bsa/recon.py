"""Bounded Git/text reconnaissance for Python and TypeScript."""

import ast
import re
from pathlib import PurePosixPath

from bsa.inventory import exclusion, read_text_blob, surface, tree_entries

TS_EXPORT = re.compile(r"^export\s+(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\b")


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
    if suffix == ".ts":
        symbols = []
        for number, line in enumerate(text.split("\n"), 1):
            match = TS_EXPORT.match(line)
            if match:
                symbols.append({"name": match.group(1), "line": number})
        return symbols, "text-only-declarations"
    return [], "language-coverage-unavailable"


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
            "language": {".py": "python", ".ts": "typescript"}.get(suffix, "unknown"),
            "declarations": symbols, "limitation": limitation,
        })
    return {
        "source_commit": commit, "adapter": "git-text", "status": "partial",
        "reason": "Upstream static analyzer not enabled; see ADR-004",
        "components": components,
    }
