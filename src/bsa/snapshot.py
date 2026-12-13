"""Read-only, local Git snapshot operations."""

import json
import os
import stat
import subprocess
from pathlib import Path

from bsa.artifacts import canonical_hash, validate_bundle


class SnapshotError(ValueError):
    """The source or output is unsuitable for an isolated snapshot."""


def is_redirected(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def nonsymlink_path(raw):
    path = Path(raw).absolute()
    if os.name == "nt" and (
        path.drive.replace(chr(92), "/").startswith(("//?/", "//./"))
        or any(":" in part or part.endswith((" ", ".")) for part in path.parts[1:])
    ):
        raise SnapshotError("Windows device paths, streams and path aliases are unsupported")
    if ".." in path.parts or any(is_redirected(p) for p in (path, *path.parents)):
        raise SnapshotError("Paths with parent traversal, symlinks or reparse points are unsupported")
    return path


def ensure_disjoint(source, target):
    for child, parent in ((source, target), (target, source)):
        if child.is_relative_to(parent):
            raise SnapshotError("Source and run directories must be disjoint")
        if parent.exists() and any(
            part.exists() and part.samefile(parent) for part in (child, *child.parents)
        ):
            raise SnapshotError("Source and run directories must be disjoint")


def git_read(root, *args):
    # No inherited Git configuration overrides, replacement refs or lazy network fetch.
    settings = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    settings.update(
        GIT_CONFIG_NOSYSTEM="1",
        GIT_ALLOW_PROTOCOL="",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_NO_REPLACE_OBJECTS="1",
        GIT_NO_LAZY_FETCH="1",
        GIT_OPTIONAL_LOCKS="0",
        GIT_TERMINAL_PROMPT="0",
    )
    try:
        return subprocess.run(
            ["git", "-C", str(root), "-c", "maintenance.auto=false", "-c", "gc.auto=0", *args],
            env=settings, stdin=subprocess.DEVNULL,
            capture_output=True, check=True, timeout=30,
        ).stdout
    except (OSError, subprocess.SubprocessError) as error:
        raise SnapshotError(f"Local Git {args[0]} failed") from error


def snapshot(root, ref):
    root = nonsymlink_path(root)
    metadata = nonsymlink_path(root / ".git")
    if not metadata.is_dir():
        raise SnapshotError("Expected an ordinary Git repository root with local metadata")
    alternates = nonsymlink_path(metadata / "objects" / "info" / "alternates")
    common = nonsymlink_path(metadata / "commondir")
    if common.exists() or alternates.exists():
        raise SnapshotError("Shared Git object storage is unsupported")
    result = git_read(root, "rev-parse", "--show-toplevel")
    if Path(os.fsdecode(result.removesuffix(b"\n"))) != root:
        raise SnapshotError("Git repository root mismatch")
    commit = git_read(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
    return root, commit.decode("ascii").strip()


def read_run(run_path):
    target = nonsymlink_path(run_path)
    config_path = nonsymlink_path(target / "run.json")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or set(config) != {"source", "manifest"}:
        raise SnapshotError("Invalid run configuration")
    manifest = config["manifest"]
    validate_bundle({
        "manifest": manifest, "evidence": [], "claims": [], "requirements": [], "tasks": [],
    })
    if not isinstance(config["source"], str):
        raise SnapshotError("Invalid run source")
    source, commit = snapshot(config["source"], manifest["source_commit"])
    if commit != manifest["source_commit"]:
        raise SnapshotError("Run commit mismatch")
    ensure_disjoint(source, target)
    if canonical_hash({
        "source": str(source), "exclusions": manifest["exclusions"],
    }) != manifest["config_hash"]:
        raise SnapshotError("Run configuration hash mismatch")
    return target, source, manifest
