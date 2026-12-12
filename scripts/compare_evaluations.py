"""Compare completed BSA-020 campaigns offline and triage fixture B decisions."""

import argparse
import json
from pathlib import Path
from statistics import median

from scripts import evaluate_blind as bench


def aggregate(trials):
    matched = sum(trial["matched"] for trial in trials)
    emitted = sum(trial["emitted"] for trial in trials)
    golden = sum(trial["golden"] for trial in trials)
    extra = sum(trial["extra"] for trial in trials)
    return {
        "matched": matched, "emitted": emitted, "golden": golden, "extra": extra,
        "precision": bench.ratio(matched, emitted), "recall": bench.ratio(matched, golden),
        "precision_including_supported_extras": bench.ratio(matched + extra, emitted),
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
                "matched", "emitted", "golden", "extra", "matched_predictions",
            )):
                raise ValueError(f"{trial}: decisions differ from the recorded scores")
            matched_sets.append(set(rescored["matched_golden_ids"]))
            if fixture == "b":
                diagnostics.append({
                    "trial": trial, "protocol_errors": issues,
                    "evidence_mismatches": rescored["evidence_diagnostics"],
                    "decisions": [
                        review[index] | {"counted_as_golden": index in rescored["matched_predictions"]}
                        for index in sorted(review)
                    ],
                    **triage(predictions, gold, review, set(rescored["matched_predictions"])),
                })
        fixtures[fixture] = aggregate(rows) | {
            "repeats": [{key: item[key] for key in ("repeat", "precision", "recall", "matched",
                                                     "precision_including_supported_extras",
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


def check_context(old, new):
    fields = ("protocol", "fixtures", "repeats", "golden", "sources",
              "extract_instruction", "review_instruction")
    changed = [key for key in fields if old[key] != new[key]]
    if changed:
        raise ValueError(f"Campaigns have different comparison context: {', '.join(changed)}")


def metric_delta(old, new):
    return {
        name: new["aggregate"][name] - old["aggregate"][name]
        if new["aggregate"][name] is not None and old["aggregate"][name] is not None else None
        for name in ("precision", "recall", "precision_including_supported_extras")
    } | {
        "estimated_microusd": new["estimated_microusd"] - old["estimated_microusd"],
        "api_elapsed_ms": new["api_elapsed_ms"] - old["api_elapsed_ms"]
        if new["api_elapsed_ms"] is not None and old["api_elapsed_ms"] is not None else None,
    }


def review_delta(old, new):
    delta = metric_delta(old, new)
    def subtotal(campaign, field):
        calls = [campaign["stages"][phase][field] for phase in ("review", "review-repair")]
        return sum(calls) if all(value is not None for value in calls) else None

    for field in ("estimated_microusd", "api_elapsed_ms"):
        before, after = subtotal(old, field), subtotal(new, field)
        delta[field] = after - before if before is not None and after is not None else None
    return delta


def changed_b_decisions(old, new):
    changes = []
    for before, after in zip(old["fixture_b_diagnostics"], new["fixture_b_diagnostics"], strict=True):
        for left, right in zip(before["decisions"], after["decisions"], strict=True):
            fields = ("verdict", "gold_id", "counted_as_golden")
            if any(left[field] != right[field] for field in fields):
                changes.append({"trial": before["trial"], "before": left, "after": right})
    return changes


def compare(baseline, candidate, reevaluation=None):
    old_context, old = summarize(baseline)
    new_context, new = summarize(candidate)
    check_context(old_context, new_context)
    if old["evaluator"] != new["evaluator"]:
        raise ValueError("Reference and comparison must use the same evaluator")
    result = {"reference": old, "comparison": new, "delta": metric_delta(old, new)}
    if reevaluation is not None:
        context, review_only = summarize(reevaluation)
        check_context(new_context, context)
        prior = bench.read_json(candidate / "report.json")
        current = bench.read_json(reevaluation / "report.json")
        provenance = current["extraction_provenance"]
        hashes = {f"{row['repeat']}-{row['fixture']}": row["prediction_sha256"]
                  for row in prior["trials"]}
        current_hashes = {f"{row['repeat']}-{row['fixture']}": row["prediction_sha256"]
                          for row in current["trials"]}
        if (new["extractor"] != review_only["extractor"]
                or ("report_sha256" in provenance
                    and provenance["report_sha256"] != bench.json_digest(prior))
                or provenance["context_sha256"] != bench.json_digest(new_context)
                or provenance["prediction_sha256"] != hashes or current_hashes != hashes
                or review_only["stages"]["extract"]["calls"] != 0):
            raise ValueError("Reevaluation did not use the exact six comparison extractions")
        result.update(
            reevaluation=review_only, evaluator_delta=review_delta(new, review_only),
            fixture_b_evaluator_changes=changed_b_decisions(new, review_only),
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--reevaluation", type=Path)
    args = parser.parse_args()
    if args.reevaluation is not None and args.candidate is None:
        parser.error("--reevaluation requires --candidate")
    try:
        result = (compare(args.baseline, args.candidate, args.reevaluation)
                  if args.candidate else summarize(args.baseline)[1])
    except (OSError, ValueError, KeyError, bench.EvaluationError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
