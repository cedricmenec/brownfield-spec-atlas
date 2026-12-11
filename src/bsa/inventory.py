"""Inventory an immutable Git tree with a reason for every path."""

import fnmatch
import os
from pathlib import PurePosixPath

from bsa.artifacts import stable_id
from bsa.security import has_sensitive_text
from bsa.snapshot import git_read

MAX_FILE_BYTES = 256 * 1024
SECRET_EXTENSIONS = {".env", ".key", ".pem", ".p12", ".pfx", ".jks", ".kdbx"}
DATA_EXTENSIONS = {".csv", ".db", ".dump", ".sqlite", ".sqlite3", ".bak"}
GENERATED_DIRECTORIES = {"node_modules", "vendor", "dist", "build", "__pycache__", "coverage"}


def tree_entries(root, commit):
    raw = git_read(root, "ls-tree", "-rlz", "--full-tree", commit)
    for record in raw.split(b"\x00"):
        if not record:
            continue
        meta, path = record.split(b"\t", 1)
        mode, kind, oid, size = meta.decode("ascii").split()
        yield {
            "path": os.fsdecode(path), "mode": mode, "kind": kind, "blob_hash": oid,
            "size": None if size == "-" else int(size),
        }


def exclusion(entry, patterns):
    if has_sensitive_text(entry["path"]):
        return "sensitive-path"
    path = PurePosixPath(entry["path"])
    name = path.name.lower()
    if entry["kind"] != "blob" or entry["mode"] not in {"100644", "100755"}:
        return "non-regular-entry"
    if (
        name.startswith(".env") or path.suffix.lower() in SECRET_EXTENSIONS
        or name in {"id_rsa", "id_ed25519", ".npmrc", ".pypirc", "credentials", "secrets.json"}
    ):
        return "potential-secret"
    if path.suffix.lower() in DATA_EXTENSIONS:
        return "data-file"
    if GENERATED_DIRECTORIES.intersection(path.parts[:-1]) or name.endswith((".min.js", ".map")):
        return "generated-or-vendored"
    if any(fnmatch.fnmatchcase(entry["path"], pattern) for pattern in patterns):
        return "configured-exclusion"
    if entry["size"] > MAX_FILE_BYTES:
        return "oversized"
    return None


def read_text_blob(root, entry):
    raw = git_read(root, "cat-file", "blob", entry["blob_hash"])
    if raw.startswith(b"version https://git-lfs.github.com/spec/v1\n"):
        return None, "lfs-pointer"
    if b"\x00" in raw:
        return None, "binary"
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None, "non-utf8"
    if has_sensitive_text(text):
        return None, "potential-secret"
    return text, None


def surface(path):
    path = PurePosixPath(path)
    name = path.name.lower()
    if "tests" in path.parts or name.startswith(("test_", "spec_")) or ".test." in name:
        return "test"
    if name in {"package.json", "pyproject.toml", "requirements.txt", "go.mod", "cargo.toml"}:
        return "manifest"
    if name.startswith(("dockerfile", "compose", "docker-compose")):
        return "deployment"
    if "migrations" in path.parts:
        return "data"
    if path.suffix in {".yaml", ".yml", ".toml", ".ini", ".json"}:
        return "configuration"
    if path.suffix in {".md", ".rst", ".txt"}:
        return "documentation"
    return "code-or-other"


def inventory(root, commit, patterns):
    entries = []
    units = []
    for entry in tree_entries(root, commit):
        reason = exclusion(entry, patterns)
        if reason is None:
            _, reason = read_text_blob(root, entry)
        path = entry["path"]
        if reason == "sensitive-path":
            path = f"[redacted-{stable_id('path', path)}]"
            entry = entry | {"path": path}
        units.append({
            "id": stable_id("scope", path),
            "path": path,
            "surface_kind": surface(path),
            "status": "ignored" if reason else "partial",
            "reason": reason or "inventoried; semantic analysis pending",
        })
        entries.append(entry)
    eligible = sum(unit["status"] != "ignored" for unit in units)
    return {
        "source_commit": commit, "tracked": len(entries),
        "eligible": eligible, "excluded": len(entries) - eligible, "entries": entries,
    }, {"source_commit": commit, "units": units}
