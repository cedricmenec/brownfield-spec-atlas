"""A sequential host-agent exchange over a pinned snapshot."""

import json

from bsa.artifacts import ArtifactError, canonical_hash, stable_id, validate_bundle
from bsa.budget import reserve_submission
from bsa.evidence import EvidenceResolver
from bsa.inventory import inventory
from bsa.output import write_json
from bsa.snapshot import nonsymlink_path, read_run


def task_plan(source, manifest):
    summary, ledger = inventory(source, manifest["source_commit"], manifest["exclusions"])
    prep_key = [manifest["run_id"], "inventory", manifest["config_hash"]]
    prerequisite = {
        "id": stable_id("task", prep_key), "stage": "inventory",
        "scope_id": manifest["run_id"], "dependencies": [],
        "input_hash": canonical_hash(prep_key), "attempts": 1,
        "status": "validated", "output_hash": canonical_hash([summary, ledger]),
    }
    tasks = []
    for unit in ledger["units"]:
        if unit["status"] == "ignored":
            continue
        key = [manifest["run_id"], "extract", unit["path"]]
        task = {
            "id": stable_id("task", key), "stage": "extract", "scope_id": unit["id"],
            "dependencies": [prerequisite["id"]],
            "input_hash": canonical_hash([key, prerequisite["output_hash"]]),
            "attempts": 0, "status": "pending", "output_hash": None,
        }
        tasks.append((task, unit["path"]))
    return prerequisite, tasks


def result_path(target, task_id):
    return nonsymlink_path(target / f"{task_id}.json")


def next_task(run):
    target, source, manifest = read_run(run)
    prerequisite, tasks = task_plan(source, manifest)
    resolver = EvidenceResolver(source, manifest["source_commit"], manifest["exclusions"])
    for task, path in tasks:
        result = result_path(target, task["id"])
        if result.exists():
            bundle = json.loads(result.read_text(encoding="utf-8"))
            _verify_bundle(bundle, task, path, manifest, resolver, prerequisite)
        else:
            return {
                "task": task, "commit": manifest["source_commit"], "path": path,
                "result_fields": ["statement", "start_line", "end_line"],
            }
    return {"task": None}


def _verify_bundle(bundle, task, path, manifest, resolver, prerequisite):
    validate_bundle(bundle)
    if bundle["manifest"] != manifest or len(bundle["tasks"]) != 2 or bundle["tasks"][0] != prerequisite:
        raise ArtifactError("Result run mismatch")
    completed = bundle["tasks"][1]
    content = {name: bundle[name] for name in ("evidence", "claims", "requirements")}
    expected = task | {
        "attempts": completed["attempts"], "status": "validated",
        "output_hash": canonical_hash(content),
    }
    if completed != expected or not 1 <= completed["attempts"] <= 2:
        raise ArtifactError("Result task or hash mismatch")
    if len(bundle["evidence"]) != 1 or len(bundle["claims"]) != 1:
        raise ArtifactError("Expected one evidence record and one claim")
    evidence = bundle["evidence"][0]
    claim = bundle["claims"][0]
    if evidence["path"] != path or claim["scope_id"] != task["scope_id"]:
        raise ArtifactError("Result is outside its assigned scope")
    resolver.verify(evidence)


def submit(run, task_id, payload):
    target, source, manifest = read_run(run)
    prerequisite, tasks = task_plan(source, manifest)
    task_paths = {task["id"]: (task, path) for task, path in tasks}
    if task_id not in task_paths:
        raise ArtifactError("Unknown task ID")
    task, path = task_paths[task_id]
    destination = result_path(target, task_id)
    if destination.exists():
        raise ArtifactError("Task already submitted")
    attempt = reserve_submission(target, task_id)
    if not isinstance(payload, dict) or set(payload) != {"statement", "start_line", "end_line"}:
        raise ArtifactError("Invalid host result fields")
    statement = payload["statement"]
    if not isinstance(statement, str) or not statement.strip() or len(statement) > 1024:
        raise ArtifactError("Expected a non-empty bounded statement")
    resolver = EvidenceResolver(source, manifest["source_commit"], manifest["exclusions"])
    evidence = resolver.reference(path, payload["start_line"], payload["end_line"], "implementation")
    claim = {
        "id": stable_id("claim", [task_id, statement, evidence["id"]]),
        "statement": statement, "category": "rule", "status": "observed",
        "scope_id": task["scope_id"], "evidence_ids": [evidence["id"]],
        "contrary_evidence_ids": [],
    }
    content = {"evidence": [evidence], "claims": [claim], "requirements": []}
    completed = task | {"status": "validated", "attempts": attempt, "output_hash": canonical_hash(content)}
    bundle = {"manifest": manifest, "tasks": [prerequisite, completed], **content}
    _verify_bundle(bundle, task, path, manifest, resolver, prerequisite)
    write_json(destination, bundle, overwrite=False)
    return bundle


def collect_results(run):
    target, source, manifest = read_run(run)
    results = []
    prerequisite, tasks = task_plan(source, manifest)
    resolver = EvidenceResolver(source, manifest["source_commit"], manifest["exclusions"])
    for task, path in tasks:
        result = result_path(target, task["id"])
        if result.exists():
            bundle = json.loads(result.read_text(encoding="utf-8"))
            _verify_bundle(bundle, task, path, manifest, resolver, prerequisite)
            results.append(bundle)
    return results, len(tasks) - len(results)


def validate_run(run):
    results, pending = collect_results(run)
    if not results:
        raise ArtifactError("No submitted results to validate")
    return {"validated": len(results), "pending": pending}
