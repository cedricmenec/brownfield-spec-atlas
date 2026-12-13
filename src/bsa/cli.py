"""Local BSA command-line interface."""

import argparse
import json
import sys
from importlib.metadata import version
from pathlib import Path

from bsa.architecture import architecture
from bsa.artifacts import ArtifactError, canonical_hash, stable_id, validate_bundle
from bsa.audit import audit_requirements
from bsa.budget import BudgetExhausted, configure_budget, usage_report
from bsa.decisions import human_decisions, record_decision
from bsa.domain import build_domain_map
from bsa.evidence import EvidenceResolver
from bsa.extraction import extract_requirements
from bsa.inventory import inventory
from bsa.openspec import ValidatorUnavailable
from bsa.output import write_json
from bsa.publish import publish
from bsa.recon import recognize
from bsa.refresh import plan_refresh
from bsa.security import read_host_payload
from bsa.snapshot import SnapshotError, ensure_disjoint, nonsymlink_path, read_run, snapshot
from bsa.spec_diff import compare_specs
from bsa.workflow import next_task, submit, validate_run


def initialize(repo, ref, out, exclusions):
    source, commit = snapshot(repo, ref)
    target = nonsymlink_path(out)
    ensure_disjoint(source, target)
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
    config_path = nonsymlink_path(target / "run.json")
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
    for command in (
        "next", "submit", "validate", "recon", "architecture", "domain", "extract", "audit", "export", "excerpt", "budget", "status",
    ):
        action = subcommands.add_parser(command)
        action.add_argument("--run", required=True)
        if command == "submit":
            action.add_argument("--task", required=True)
        if command in {"submit", "domain", "extract", "audit"}:
            action.add_argument("--file", type=Path, required=True)
        if command == "export":
            action.add_argument("--openspec", default="openspec")
        if command == "excerpt":
            action.add_argument("--path", required=True)
            action.add_argument("--start", type=int, required=True)
            action.add_argument("--end", type=int, required=True)
        if command == "budget":
            action.add_argument("--max-submissions", type=int, default=100)
            action.add_argument("--max-seconds", type=int, default=3600)
            action.add_argument("--require-cost", action="store_true")
    refresh = subcommands.add_parser("refresh", help="plan a read-only refresh from a reviewed run")
    refresh.add_argument("--run", required=True)
    refresh.add_argument("--ref", required=True)
    decide = subcommands.add_parser("decide", help="record an authorized human answer")
    decide.add_argument("--run", required=True)
    decide.add_argument("--file", type=Path, required=True)
    decisions = subcommands.add_parser("decisions", help="read the human decision journal")
    decisions.add_argument("--run", required=True)
    diff = subcommands.add_parser("diff-specs", help="compare audited candidates with a pinned spec baseline")
    diff.add_argument("--run", required=True)
    diff.add_argument("--base-ref", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            result = initialize(args.repo, args.ref, args.out, args.exclude)
        elif args.command == "refresh":
            result = plan_refresh(args.run, args.ref)
        elif args.command == "diff-specs":
            result = compare_specs(args.run, args.base_ref)
        elif args.command == "decide":
            result = record_decision(args.run, read_host_payload(args.file))
        elif args.command == "decisions":
            result = human_decisions(args.run)
        elif args.command == "inventory":
            target, source, manifest = read_run(args.run)
            result, ledger = inventory(source, manifest["source_commit"], manifest["exclusions"])
            write_json(target / "inventory.json", result)
            write_json(target / "scope-ledger.json", ledger)
        elif args.command == "architecture":
            target, source, manifest = read_run(args.run)
            result = architecture(source, manifest)
            write_json(target / "architecture.json", result)
        elif args.command == "domain":
            target, source, manifest = read_run(args.run)
            proposals = read_host_payload(args.file)
            result = build_domain_map(source, manifest, proposals)
            write_json(target / "domain-map.json", result)
        elif args.command == "extract":
            target, source, manifest = read_run(args.run)
            domain_path = nonsymlink_path(target / "domain-map.json")
            domain = json.loads(domain_path.read_text(encoding="utf-8"))
            observations = read_host_payload(args.file)
            result = extract_requirements(source, manifest, domain, observations)
            write_json(target / "extraction.json", result)
        elif args.command == "audit":
            target, source, manifest = read_run(args.run)
            extracted_path = nonsymlink_path(target / "extraction.json")
            extracted = json.loads(extracted_path.read_text(encoding="utf-8"))
            decisions = read_host_payload(args.file)
            result = audit_requirements(source, manifest, extracted, decisions)
            write_json(target / "audit.json", result)
        elif args.command == "export":
            result = publish(args.run, args.openspec)
        elif args.command == "excerpt":
            _, source, manifest = read_run(args.run)
            resolver = EvidenceResolver(source, manifest["source_commit"], manifest["exclusions"])
            result = resolver.excerpt(args.path, args.start, args.end)
        elif args.command in {"budget", "status"}:
            target, _, _ = read_run(args.run)
            result = (
                configure_budget(target, args.max_submissions, args.max_seconds, args.require_cost)
                if args.command == "budget" else usage_report(target)
            )
        elif args.command == "recon":
            target, source, manifest = read_run(args.run)
            result = recognize(source, manifest)
            write_json(target / "recon.json", result)
        elif args.command == "next":
            result = next_task(args.run)
        elif args.command == "submit":
            result = submit(args.run, args.task, read_host_payload(args.file))
        else:
            result = validate_run(args.run)
        print(json.dumps(result))
    except ValidatorUnavailable as error:
        print(f"bsa: {error}", file=sys.stderr)
        return 5
    except BudgetExhausted as error:
        print(f"bsa: {error}", file=sys.stderr)
        return 4
    except ArtifactError as error:
        print(f"bsa: {error}", file=sys.stderr)
        return 3
    except (SnapshotError, OSError, json.JSONDecodeError) as error:
        print(f"bsa: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
