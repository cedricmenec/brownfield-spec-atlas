"""Measure the local BSA pipeline on a generated, static synthetic monorepo."""

import argparse
import json
import platform
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter

from bsa.architecture import architecture
from bsa.audit import audit_requirements
from bsa.cli import initialize
from bsa.domain import build_domain_map
from bsa.extraction import extract_requirements
from bsa.inventory import inventory
from bsa.output import write_json
from bsa.publish import publish
from bsa.spec_diff import compare_specs


def synthetic_source(root, count):
    source = root / "source"
    source.mkdir()
    observations = []
    for index in range(count):
        package = source / f"services/unit_{index // 4:02d}"
        package.mkdir(parents=True, exist_ok=True)
        (package / "pyproject.toml").write_text('[project]\nname = "limits"\n', encoding="utf-8")
        implementation = package / f"limit_{index:03d}.py"
        limit = index + 10
        implementation.write_text(
            f"def admit(quantity):\n    if quantity > {limit}:\n        return 409\n    return 204\n",
            encoding="utf-8",
        )
        for guide in ("usage", "setup", "maintenance", "releases"):
            (package / f"{guide}_{index:03d}.md").write_text(f"# {guide.title()} guide\n", encoding="utf-8")
        observations.append({
            "title": f"Quantity limit {index:03d}", "behavior": f"reject quantities greater than {limit}",
            "scenarios": [{
                "given": [f"The quantity exceeds {limit}"], "when": "the request is checked",
                "then": ["return HTTP 409"], "type": "error",
                "anchor": {
                    "path": implementation.relative_to(source).as_posix(), "start_line": 1, "end_line": 3,
                },
            }],
        })
    hooks = root / "hooks"
    hooks.mkdir()
    git = ["git", "-C", str(source), "-c", f"core.hooksPath={hooks}", "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q", "--template="], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([
        *git, "-c", "user.name=BSA", "-c", "user.email=bsa@example.invalid",
        "commit", "-qm", "Synthetic static scaling corpus",
    ], check=True)
    return source, observations


def measure(root, count, openspec):
    source, observations = synthetic_source(root, count)
    run = root / "run"
    timings = {}

    def timed(stage, action, *args):
        start = perf_counter()
        result = action(*args)
        timings[stage] = perf_counter() - start
        return result

    manifest = timed("initialize", initialize, source, "HEAD", run, [])
    index, ledger = timed("inventory", inventory, source, manifest["source_commit"], [])
    topology = timed("architecture", architecture, source, manifest)
    domain = timed("domain", build_domain_map, source, manifest, [{
        "name": "Quantity controls", "responsibility": "Enforce limits",
        "actors": ["Caller"], "glossary": {"Quantity": "Number of units"}, "dependencies": [],
        "anchor": observations[0]["scenarios"][0]["anchor"],
    }])
    for observation in observations:
        observation["capability_id"] = domain["capabilities"][0]["id"]
    extracted = timed("extract-prepared", extract_requirements, source, manifest, domain, observations)
    decisions = [{
        "requirement_id": row["id"], "outcome": "supported", "counterexamples": [],
        "reason": "Prepared for the generated synthetic fixture",
    } for row in extracted["requirements"]]
    audited = timed("audit-prepared", audit_requirements, source, manifest, extracted, decisions)
    artifacts = {
        "inventory": index, "scope-ledger": ledger, "architecture": topology,
        "domain-map": domain, "extraction": extracted, "audit": audited,
    }
    start = perf_counter()
    for name, value in artifacts.items():
        write_json(run / f"{name}.json", value)
    timings["artifact-write"] = perf_counter() - start
    timed("publish-openspec", publish, run, openspec)
    timed("reopen-and-diff", compare_specs, run, "HEAD")
    accepted = sum(row["export_status"] == "eligible" for row in audited["bundle"]["requirements"])
    if accepted != count:
        raise RuntimeError(f"Expected {count} exportable synthetic requirements, got {accepted}")
    return {
        "files": index["eligible"], "source_bytes": sum(entry["size"] for entry in index["entries"]),
        "requirements": accepted,
        "artifact_bytes": sum(path.stat().st_size for path in run.rglob("*") if path.is_file()),
        "seconds": timings, "total_seconds": sum(timings.values()),
        "external_api_calls": 0, "external_api_usd_per_requirement": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openspec", default="openspec")
    args = parser.parse_args()
    reports = []
    for count in (8, 80):
        trials = []
        for _ in range(3):
            with tempfile.TemporaryDirectory(prefix="bsa-scaling-") as directory:
                trials.append(measure(Path(directory).resolve(), count, args.openspec))
        seconds = statistics.median(trial["total_seconds"] for trial in trials)
        reports.append({
            "trials": trials, "median_seconds": seconds,
            "median_ms_per_file": 1000 * seconds / trials[0]["files"],
            "median_ms_per_requirement": 1000 * seconds / count,
        })
    report = {
        "workload": "synthetic-generated-prepared-observations-and-decisions",
        "python": platform.python_version(), "system": platform.system(),
        "git": subprocess.check_output(["git", "--version"], text=True).strip(),
        "opportunity_cost_measured": False, "discoverability_measured": False,
        "reports": reports,
    }
    json.dump(report, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
