"""Invoke the pinned OpenSpec validator without a command shell."""

import os
import shutil
import subprocess
from pathlib import Path

VERSION = "2.4.0"


class ValidatorUnavailable(ValueError):
    """The pinned OpenSpec validator is unavailable."""


def validator_command(executable):
    located = shutil.which(executable)
    if located is None:
        raise ValidatorUnavailable(f"Install OpenSpec {VERSION} or pass --openspec")
    path = Path(located).absolute()
    if os.name == "nt" and path.suffix.casefold() in {".cmd", ".bat", ".ps1"}:
        if path.name.casefold() != "openspec.cmd":
            raise ValidatorUnavailable("Use the openspec.cmd shim from an npm installation")
        # npm places local shims in node_modules/.bin and global ones beside node_modules.
        modules = path.parent.parent if path.parent.name == ".bin" else path.parent / "node_modules"
        entry = modules / "@fission-ai" / "openspec" / "bin" / "openspec.js"
        node = shutil.which("node.exe")
        if node is None or not entry.is_file():
            raise ValidatorUnavailable("Could not locate Node.js and the OpenSpec npm entry point")
        return [node, str(entry)]
    return [str(path)]


def run_validator(command, *args, cwd=None, check=True):
    env = {
        key: value for key, value in os.environ.items()
        if key.upper() != "OPENAI_API_KEY"
    }
    env["OPENSPEC_TELEMETRY"] = "0"
    return subprocess.run(
        [*command, *args], cwd=cwd, check=check, timeout=30, stdin=subprocess.DEVNULL,
        capture_output=True, encoding="utf-8", errors="replace", env=env,
    )


def require_validator(executable):
    command = validator_command(executable)
    try:
        version = run_validator(command, "--version")
    except (OSError, subprocess.SubprocessError) as error:
        raise ValidatorUnavailable("OpenSpec version check failed") from error
    if version.stdout.strip() != VERSION:
        raise ValidatorUnavailable(f"OpenSpec {VERSION} is required")
    return command
