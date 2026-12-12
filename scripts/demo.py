"""Replay a small, static BSA run on the synthetic invitation fixture."""

import argparse
import json
import subprocess
from pathlib import Path

from bsa.cli import main as bsa

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_FILES = {
    "a": ("invitations.ts", "synthetic-secret.env"),
    "b": ("contradictory_contract.py", "orders.py"),
    "holdout": ("reservations.py",),
}


def fixture_snapshot(root, fixture):
    source = root / "source"
    source.mkdir()
    for name in FIXTURE_FILES[fixture]:
        path = ROOT / "tests" / "fixtures" / fixture / name
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Expected a regular fixture file: {name}")
        (source / name).write_bytes(path.read_bytes())
    hooks = root / "disabled-git-hooks"
    hooks.mkdir()
    git = ["git", "-C", str(source), "-c", f"core.hooksPath={hooks}",
           "-c", "core.autocrlf=false", "-c", "maintenance.auto=false", "-c", "gc.auto=0"]
    subprocess.run([*git, "init", "-q", "--template="], check=True)
    subprocess.run([*git, "add", "--force", "--", *FIXTURE_FILES[fixture]], check=True)
    subprocess.run([
        *git, "-c", "user.name=BSA", "-c", "user.email=bsa@example.invalid",
        "commit", "-qm", "Synthetic fixture",
    ], check=True)
    return source


def replay(root, openspec):
    source = fixture_snapshot(root, "a")
    run = root / "run"
    payload = root / "host-result.json"

    def stage(command, *args, data=None):
        if data is not None:
            payload.write_text(json.dumps(data), encoding="utf-8")
            args = (*args, "--file", str(payload))
        code = bsa([command, *args])
        if code:
            raise SystemExit(code)

    stage("init", "--repo", str(source), "--out", str(run))
    run_args = ("--run", str(run))
    stage("inventory", *run_args)
    stage("architecture", *run_args)
    anchor = {"path": "invitations.ts", "start_line": 11, "end_line": 12}
    stage("excerpt", *run_args, "--path", anchor["path"], "--start", "11", "--end", "12")
    stage("domain", *run_args, data=[{
        "name": "Tenant invitations", "responsibility": "Create invitations",
        "actors": ["Administrator"], "glossary": {"Invitation": "Pending invitation to join"},
        "dependencies": [], "anchor": anchor,
    }])
    domain = json.loads((run / "domain-map.json").read_text())
    stage("extract", *run_args, data=[{
        "capability_id": domain["capabilities"][0]["id"], "title": "Restrict tenant invitation",
        "behavior": "refuse invitations requested by non-administrators",
        "scenarios": [{
            "given": ["Invitations are enabled", "The caller lacks the admin role"],
            "when": "the caller requests an invitation", "then": ["return HTTP 403"],
            "type": "error", "anchor": {"path": "invitations.ts", "start_line": 12, "end_line": 12},
        }],
    }])
    extraction = json.loads((run / "extraction.json").read_text())
    stage("audit", *run_args, data=[{
        "requirement_id": extraction["requirements"][0]["id"], "outcome": "supported",
        "reason": "The role check runs before transaction and invitation creation.",
        "counterexamples": [],
    }])
    stage("export", *run_args, "--openspec", openspec)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new directory for demo files")
    parser.add_argument("--openspec", default="openspec")
    args = parser.parse_args()
    args.out.mkdir(mode=0o700)
    replay(args.out, args.openspec)
