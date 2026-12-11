"""Local BSA command-line interface."""

import argparse
import json
import sys
from importlib.metadata import version

from bsa.artifacts import ArtifactError, canonical_hash, stable_id, validate_bundle
from bsa.inventory import inventory
from bsa.output import write_json
from bsa.snapshot import SnapshotError, nonsymlink_path, read_run, snapshot


def initialize(repo, ref, out, exclusions):
    source, commit = snapshot(repo, ref)
    target = nonsymlink_path(out)
    if target.is_relative_to(source) or source.is_relative_to(target):
        raise SnapshotError("Source and run directories must be disjoint")
    exclusions = sorted(set(exclusions))
    repo_id = stable_id("repo", str(source))
    manifest = {
        "schema_version": 1,
        "run_id": stable_id("run", [repo_id, commit, exclusions]),
        "repo_id": repo_id,
        "source_commit": commit,
        "config_hash": canonical_hash({"source": str(source), "exclusions": exclusions}),
        "versions": {"bsa": version("brownfield-spec-atlas")},
        "exclusions": exclusions,
    }
    validate_bundle({
        "manifest": manifest, "evidence": [], "claims": [], "requirements": [], "tasks": [],
    })

    config = {"source": str(source), "manifest": manifest}
    config_path = target / "run.json"
    try:
        target.mkdir(mode=0o700)
    except FileExistsError:
        if not config_path.is_file() or config_path.is_symlink():
            raise SnapshotError("Existing output does not contain a regular run configuration")
        if json.loads(config_path.read_text(encoding="utf-8")) != config:
            raise SnapshotError("Existing run differs from the requested snapshot/configuration")
    else:
        with config_path.open("x", encoding="utf-8") as handle:
            json.dump(config, handle, indent=2)
            handle.write("\n")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bsa")
    subcommands = parser.add_subparsers(dest="command", required=True)
    init = subcommands.add_parser("init", help="initialize a run for an authorized local repo")
    init.add_argument("--repo", required=True)
    init.add_argument("--ref", default="HEAD")
    init.add_argument("--out", required=True)
    init.add_argument("--exclude", action="append", default=[])
    scan = subcommands.add_parser("inventory", help="inventory the pinned Git snapshot")
    scan.add_argument("--run", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            result = initialize(args.repo, args.ref, args.out, args.exclude)
        else:
            target, source, manifest = read_run(args.run)
            result, ledger = inventory(source, manifest["source_commit"], manifest["exclusions"])
            write_json(target / "inventory.json", result)
            write_json(target / "scope-ledger.json", ledger)
        print(json.dumps(result))
    except (ArtifactError, SnapshotError, OSError, json.JSONDecodeError) as error:
        print(f"bsa: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
