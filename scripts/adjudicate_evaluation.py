"""Prepare and verify independent, offline adjudication without changing BSA-020 scoring."""

import argparse
import json
import shutil
import tempfile
from pathlib import Path

from bsa.security import require_screened
from bsa.snapshot import ensure_disjoint, nonsymlink_path
from scripts import compare_evaluations as comparison
from scripts import evaluate_blind as bench

CHECKS = {"condition", "effect", "evidence", "distinct"}
VERDICTS = {"supported-extra", "duplicate", "unsupported", "unresolved"}


def signature(scenario):
    return tuple(" ".join(scenario[key].casefold().split()) for key in ("given", "when", "then")) + (
        scenario["status"],
    )


def adjudicate(packet, decisions):
    if (set(decisions) != {"packet_sha256", "reviewer", "decisions"}
            or decisions["packet_sha256"] != bench.json_digest(packet)
            or not isinstance(decisions["reviewer"], str) or not decisions["reviewer"].strip()
            or not isinstance(decisions["decisions"], list)):
        raise ValueError("Adjudication must identify the reviewer and the unchanged packet")
    by_trial = {trial["trial"]: trial for trial in packet["trials"]}
    pending = {(trial["trial"], index) for trial in packet["trials"] for index in trial["target_indices"]}
    behavior_ids = {name: set() for name in by_trial}
    signatures = {
        name: {signature(item["scenario"]) for index, item in enumerate(trial["predictions"])
               if index not in trial["target_indices"]}
        for name, trial in by_trial.items()
    }
    accepted = {name: [] for name in by_trial}
    for row in decisions["decisions"]:
        if not isinstance(row, dict) or set(row) != {
            "trial", "prediction", "verdict", "reason", "checks", "behavior_id",
        }:
            raise ValueError("Malformed adjudication decision")
        name, index = row["trial"], row["prediction"]
        key = name, index
        if type(index) is not int or key not in pending:
            raise ValueError("Invalid or repeated adjudication prediction")
        pending.remove(key)
        checks = row["checks"]
        if (row["verdict"] not in VERDICTS or not isinstance(row["reason"], str)
                or not row["reason"].strip() or not isinstance(checks, dict)
                or set(checks) != CHECKS or any(type(value) is not bool for value in checks.values())):
            raise ValueError(f"{name}/{index}: invalid adjudication verdict or checks")
        behavior_id = row["behavior_id"]
        if row["verdict"] != "supported-extra":
            if behavior_id is not None:
                raise ValueError(f"{name}/{index}: rejected observations cannot claim a behavior ID")
            continue
        item = by_trial[name]["predictions"][index]
        outcome = item["scenario"]["status"]
        if (not all(checks.values()) or not item["evidence"]
                or str(outcome) not in bench.STATUS.findall(item["excerpt"])):
            raise ValueError(f"{name}/{index}: additional behavior lacks verified checks or outcome evidence")
        scenario_signature = signature(item["scenario"])
        if (not isinstance(behavior_id, str) or not behavior_id.strip()
                or behavior_id in behavior_ids[name] or scenario_signature in signatures[name]):
            raise ValueError(f"{name}/{index}: duplicate behavior or missing behavior ID")
        behavior_ids[name].add(behavior_id)
        signatures[name].add(scenario_signature)
        accepted[name].append(index)
    if pending:
        raise ValueError(f"Missing adjudication decisions: {sorted(pending)}")
    return accepted


def receipt_index(calls):
    result = {}
    for call in calls:
        key = call["phase"], call["fixture"], call["repeat"]
        if key in result:
            raise ValueError(f"{key}: duplicate request receipt")
        result[key] = call
    return result


def verify_receipt(receipts, model, fixture, repeat, phase, payload, request=None):
    key = phase, fixture, repeat
    if key not in receipts:
        raise ValueError(f"{key}: missing request receipt")
    record = receipts[key]
    bench.verify_usage(record, bench.MODELS[model])
    if (bench.json_digest(payload) != record["response_sha256"]
            or (request is not None and bench.json_digest(request) != record["request_sha256"])):
        raise ValueError(f"{key}: request or response differs from the original receipt")


def verify_campaign(run, work):
    context, summary = comparison.summarize(run)
    report = bench.read_json(run / "report.json")
    calls = receipt_index(bench.read_json(run / "usage.json"))
    provenance = report.get("extraction_provenance")
    extracts = receipt_index(provenance["extraction_receipts"]) if provenance else calls
    trials = []
    inputs = {}
    for trial in sorted(report["trials"], key=lambda row: (row["fixture"], row["repeat"])):
        fixture = trial["fixture"]
        name = f"{trial['repeat']}-{fixture}"
        folder = work / name
        folder.mkdir()
        source, resolver, inventory, ledger, _, manifest = bench.collect_source(folder, fixture)
        if bench.json_digest(source) != context["sources"][name]:
            raise ValueError(f"{name}: source packet differs from the original campaign")
        frozen = bench.read_json(run / f"{name}-predictions.json")
        raw = {"scenarios": [row["scenario"] for row in frozen]}
        verify_receipt(
            extracts, summary["extractor"], fixture, trial["repeat"], "extract", raw,
            bench.request_payload(bench.EXTRACT, source, model=summary["extractor"]),
        )
        for phase in ("review", "review-repair"):
            if phase == "review" or (phase, fixture, trial["repeat"]) in calls:
                verify_receipt(
                    calls, summary["evaluator"], fixture, trial["repeat"], phase,
                    bench.read_json(run / f"{name}-{phase}.json"),
                )
        current = bench.freeze_predictions(raw, resolver)
        bench.rebind_predictions(frozen, current)
        gold = bench.read_json(bench.ROOT / "tests" / "golden" / f"{fixture}.json")
        predictions = []
        for row in frozen:
            proof = row["evidence"]
            excerpt = resolver.excerpt(proof["path"], proof["start_line"], proof["end_line"])["text"] if proof else ""
            predictions.append(row | {"excerpt": excerpt})
        targets = sorted(set(range(len(predictions))) - set(trial["matched_predictions"]))
        trials.append({"trial": name, "source": source, "gold": gold,
                       "predictions": predictions, "target_indices": targets})
        inputs[name] = (folder, resolver, inventory, ledger, manifest, current, trial)
    packet = {
        "campaign_context_sha256": bench.json_digest(context),
        "campaign_report_sha256": bench.json_digest(report), "trials": trials,
    }
    require_screened(packet)
    return packet, inputs, summary


def final_gate(summary, inputs, accepted, validation):
    """Apply ADR-005 to independently adjudicated results, without rewriting the run."""
    metrics = summary["aggregate"]
    confirmed = sum(map(len, accepted.values()))
    total = metrics["emitted"]
    golden = metrics["golden"]
    matched = metrics["matched"]
    conditions = {
        "semantic_precision_at_least_90_percent": total > 0 and 100 * (matched + confirmed) >= 90 * total,
        "golden_recall_at_least_80_percent": golden > 0 and 100 * matched >= 80 * golden,
        "openspec": set(validation) == set(inputs) and all(validation.values()),
        "coverage": all(
            trial["tracked"] == inventory["tracked"] == len(ledger["units"]) == trial["with_status"]
            and trial["eligible"] == inventory["eligible"]
            for _, _, inventory, ledger, _, _, trial in inputs.values()
        ),
        "source_integrity": all(payload[-1]["source_intact"] is True for payload in inputs.values()),
    }
    return {
        "adjudicated_extra_count": confirmed,
        "semantic_precision": bench.ratio(matched + confirmed, total),
        "golden_recall": bench.ratio(matched, golden),
        "golden_precision": bench.ratio(matched, total),
        "checks": conditions,
        "passed": all(conditions.values()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="new directory for offline artifacts")
    parser.add_argument("--decisions", type=Path, help="independent human adjudication JSON")
    parser.add_argument("--openspec", help="validate separate OpenSpec previews")
    parser.add_argument("--finalize", action="store_true", help="apply the approved ADR-005 gate")
    args = parser.parse_args()
    if args.finalize and (args.decisions is None or not args.openspec):
        parser.error("--finalize requires --decisions and --openspec")
    try:
        run, out = nonsymlink_path(args.run), nonsymlink_path(args.out)
        ensure_disjoint(run, out)
        with tempfile.TemporaryDirectory(prefix="bsa-adjudication-") as work:
            packet, inputs, summary = verify_campaign(run, Path(work).resolve())
            accepted = None
            if args.decisions is not None:
                decisions = bench.read_json(args.decisions)
                require_screened(decisions)
                accepted = adjudicate(packet, decisions)
            validation = None
            if args.openspec:
                validation = {}
                for name, payload in inputs.items():
                    before = bench.source_fingerprint(payload[1].source)
                    extra = accepted[name] if accepted is not None else []
                    validation[name] = bench.publish_matches(
                        *payload, args.openspec, adjudicated_extras=extra,
                    )
                    if bench.source_fingerprint(payload[1].source) != before:
                        raise ValueError(f"{name}: source changed while validating OpenSpec")
            result = {
                "policy": "ADR-005", "historical": summary,
                "packet_sha256": bench.json_digest(packet),
                "openspec_validation": validation, "independently_supported_extras": accepted,
            }
            if accepted is not None:
                metrics = summary["aggregate"]
                count = sum(map(len, accepted.values()))
                result["adjudicated_semantic_precision"] = bench.ratio(
                    metrics["matched"] + count, metrics["emitted"],
                )
            if args.finalize:
                result["final_gate"] = final_gate(summary, inputs, accepted, validation)
                result["adjudication_sha256"] = bench.json_digest(decisions)
            out.mkdir(mode=0o700)
            bench.write_json(out / "review-packet.json", packet, overwrite=False)
            bench.write_json(out / "offline-report.json", result, overwrite=False)
            if args.openspec:
                for name, valid in validation.items():
                    if valid:
                        shutil.copytree(inputs[name][0] / "run" / "candidate", out / f"{name}-preview")
        print(json.dumps(result, indent=2))
        return 3 if args.finalize and not result["final_gate"]["passed"] else 0
    except (OSError, ValueError, KeyError, TypeError, bench.EvaluationError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
