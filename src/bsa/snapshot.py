"""Read-only, local Git snapshot operations."""

import os
import subprocess
from pathlib import Path


class SnapshotError(ValueError):
    """The source or output is unsuitable for an isolated snapshot."""


def nonsymlink_path(raw):
    path = Path(raw).absolute()
    if ".." in path.parts or any(p.is_symlink() for p in (path, *path.parents)):
        raise SnapshotError("Paths with parent traversal or symlinks are unsupported")
    return path


def git_read(root, *args):
    # No inherited Git configuration overrides, replacement refs or lazy network fetch.
    settings = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    settings.update(
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_NO_REPLACE_OBJECTS="1",
        GIT_NO_LAZY_FETCH="1",
        GIT_OPTIONAL_LOCKS="0",
        GIT_TERMINAL_PROMPT="0",
    )
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args], env=settings, stdin=subprocess.DEVNULL,
            capture_output=True, check=True, timeout=30,
        ).stdout
    except (OSError, subprocess.SubprocessError) as error:
        raise SnapshotError(f"Local Git {args[0]} failed") from error


def snapshot(root, ref):
    root = nonsymlink_path(root)
    metadata = root / ".git"
    if metadata.is_symlink() or not metadata.is_dir():
        raise SnapshotError("Expected an ordinary Git repository root with local metadata")
    if (metadata / "commondir").exists() or (metadata / "objects" / "info" / "alternates").exists():
        raise SnapshotError("Shared Git object storage is unsupported")
    result = git_read(root, "rev-parse", "--show-toplevel")
    if os.fsdecode(result.removesuffix(b"\n")) != str(root):
        raise SnapshotError("Git repository root mismatch")
    commit = git_read(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
    return root, commit.decode("ascii").strip()
