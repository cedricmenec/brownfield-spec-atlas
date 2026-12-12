"""Compare two completed BSA-020 campaigns offline and triage unmatched fixture B scenarios."""

import argparse
import json
from pathlib import Path
from statistics import median

from scripts import evaluate_blind as bench


def aggregate(trials):
    matched = sum(trial["matched"] for trial in trials)
    emitted = sum(trial["emitted"] for trial in trials)
    golden = sum(trial["golden"] for trial in trials)
    return {
        "matched": matched, "emitted": emitted, "golden": golden,
        "precision": bench.ratio(matched, emitted), "recall": bench.ratio(matched, golden),
    }


def final_review(folder, name, predictions, gold):
    indices = range(len(predictions))
    ids = {scenario["id"] for scenario in gold["requirements"]}
    initial = bench.read_json(folder / f"{name}-review.json")
    retained, issues = bench.inspect_review(initial, indices, ids)
    if not issues:
        return retained, issues
    targets = sorted(set(indices) - set(retained))
    if not targets:
        targets, retained = list(indices), {}
    claimed = {row["gold_id"] for row in retained.values() if row["verdict"] == "match"}
    repair = bench.read_json(folder / f"{name}-review-repair.json")
    corrected, errors = bench.inspect_review(repair, targets, ids - claimed)
    if errors:
        raise ValueError(f"{name}: unresolved review in completed campaign")
    return retained | corrected, issues


def triage(predictions, gold, review, matched_indices):
    matched_ids = {review[index]["gold_id"] for index in matched_indices}
    unmapped = []
    for expected in gold["requirements"]:
        if expected["id"] in matched_ids:
            continue
        compatible = [
            index for index, prediction in enumerate(predictions)
            if prediction["evidence"] and bench.overlaps(prediction["scenario"], expected)
        ]
        same_path_status = [
            index for index, prediction in enumerate(predictions)
            if prediction["scenario"]["path"] == expected["evidence"]["path"]
            and prediction["scenario"]["status"] == expected["http_status"]
        ]
        unmapped.append({
            "gold_id": expected["id"],
            "compatible_evidence_needs_semantic_review": [
                {"prediction": index, "decision": review[index]} for index in compatible
            ],
            "same_path_and_status_candidates": same_path_status,
        })
    return {
        "missing_golden": unmapped,
        "unmatched_predictions": [
            {"prediction": index, "scenario": prediction["scenario"],
             "evidence_resolved": prediction["evidence"] is not None, "decision": review[index]}
            for index, prediction in enumerate(predictions) if index not in matched_indices
        ],
    }


def summarize(folder):
    report = bench.read_json(folder / "report.json")
    context = bench.read_json(folder / "evaluation-context.json")
    calls = bench.read_json(folder / "usage.json")
    trials = report["trials"]
    keys = {(item["fixture"], item["repeat"]) for item in trials}
    if keys != {(fixture, repeat) for fixture in bench.FIXTURES
                for repeat in range(1, bench.REPEATS + 1)} or len(trials) != len(keys):
        raise ValueError("Expected one completed trial per fixture and repeat")
    fixtures = {}
    diagnostics = []
    for fixture in bench.FIXTURES:
        gold = bench.read_json(bench.ROOT / "tests" / "golden" / f"{fixture}.json")
        if bench.json_digest(gold) != context["golden"][fixture]:
            raise ValueError(f"{fixture}: local golden differs from the scored campaign")
        rows = [item for item in trials if item["fixture"] == fixture]
        matched_sets = []
        for item in sorted(rows, key=lambda row: row["repeat"]):
            trial = f"{item['repeat']}-{fixture}"
            predictions = bench.read_json(folder / f"{trial}-predictions.json")
            if bench.json_digest(predictions) != item["prediction_sha256"]:
                raise ValueError(f"{trial}: frozen prediction digest mismatch")
            review, issues = final_review(folder, trial, predictions, gold)
            rescored = bench.score(predictions, gold, {"decisions": list(review.values())}, [])
            if any(rescored[field] != item[field] for field in (
                "matched", "emitted", "golden", "matched_predictions",
            )):
                raise ValueError(f"{trial}: decisions differ from the recorded scores")
            matched_sets.append(set(rescored["matched_golden_ids"]))
            if fixture == "b":
                diagnostics.append({
                    "trial": trial, "protocol_errors": issues,
                    "evidence_mismatches": rescored["evidence_diagnostics"],
                    **triage(predictions, gold, review, set(rescored["matched_predictions"])),
                })
        fixtures[fixture] = aggregate(rows) | {
            "repeats": [{key: item[key] for key in ("repeat", "precision", "recall", "matched",
                                                     "baseline_precision_proxy", "baseline_recall_proxy")}
                        for item in sorted(rows, key=lambda row: row["repeat"])],
            "matched_golden_jaccard": bench.ratio(
                len(set.intersection(*matched_sets)), len(set.union(*matched_sets)),
            ),
        }
    timing = bench.compare_metrics(calls)
    return context, {
        "extractor": report["model"],
        "evaluator": report.get("campaign", {}).get("evaluator", {}).get("name", report["model"]),
        "measurement_gate": report["passed_measurement_gate"],
        "aggregate": aggregate(trials), "fixtures": fixtures, "fixture_b_diagnostics": diagnostics,
        "api_calls": len(calls), "estimated_microusd": sum(call["estimated_microusd"] for call in calls),
        "stages": timing["stages"],
        "api_elapsed_ms": timing["elapsed_api_ms"],
        "median_extraction_request_ms": median(
            call["elapsed_ms"] for call in calls if call["phase"] == "extract"
        ) if any(call["phase"] == "extract" for call in calls) and
        all("elapsed_ms" in call for call in calls if call["phase"] == "extract") else None,
        "elapsed_this_invocation_ms": report.get("elapsed_this_invocation_ms"),
    }


def compare(baseline, candidate):
    old_context, old = summarize(baseline)
    new_context, new = summarize(candidate)
    fields = ("protocol", "fixtures", "repeats", "golden", "sources",
              "extract_instruction", "review_instruction")
    changed = [key for key in fields if old_context[key] != new_context[key]]
    if old["evaluator"] != new["evaluator"]:
        changed.append("evaluator")
    if changed:
        raise ValueError(f"Campaigns differ beyond the extractor: {', '.join(changed)}")
    return {
        "reference": old, "comparison": new,
        "delta": {
            name: new["aggregate"][name] - old["aggregate"][name]
            if new["aggregate"][name] is not None and old["aggregate"][name] is not None else None
            for name in ("precision", "recall")
        } | {
            "estimated_microusd": new["estimated_microusd"] - old["estimated_microusd"],
            "api_elapsed_ms": new["api_elapsed_ms"] - old["api_elapsed_ms"]
            if new["api_elapsed_ms"] is not None and old["api_elapsed_ms"] is not None else None,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    try:
        result = compare(args.baseline, args.candidate) if args.candidate else summarize(args.baseline)[1]
    except (OSError, ValueError, KeyError, bench.EvaluationError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
