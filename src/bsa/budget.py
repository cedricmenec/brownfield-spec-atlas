"""Track local work quotas without inferring host cost."""

import fcntl
import json
import os
import time
from contextlib import contextmanager

from bsa.artifacts import ArtifactError
from bsa.output import write_json
from bsa.snapshot import nonsymlink_path

DEFAULT_MAX_SUBMISSIONS = 100
DEFAULT_MAX_SECONDS = 3600


class BudgetExhausted(ArtifactError):
    """The local budget cannot allow another attempt."""


@contextmanager
def _lock(target):
    descriptor = os.open(
        target / ".usage.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600,
    )
    with os.fdopen(descriptor, "rb") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def _usage(target):
    path = nonsymlink_path(target / "usage.json")
    if path.exists():
        return path, json.loads(path.read_text(encoding="utf-8"))
    return path, {
        "started_at": time.time(), "submissions": 0, "attempts": {},
        "limits": {"submissions": DEFAULT_MAX_SUBMISSIONS, "elapsed_seconds": DEFAULT_MAX_SECONDS},
        "cost_micros": None, "measurement_source": "unknown", "status": "active",
        "stop_reason": None,
    }


def configure_budget(target, submissions, seconds, require_cost):
    if submissions < 1 or seconds < 1:
        raise ArtifactError("Budget limits must be positive")
    with _lock(target):
        path, usage = _usage(target)
        if path.exists():
            raise ArtifactError("Budget is fixed once the run ledger exists")
        usage["limits"] = {
            "submissions": submissions, "elapsed_seconds": seconds, "require_cost": require_cost,
        }
        write_json(path, usage)
        return usage


def reserve_submission(target, task_id):
    with _lock(target):
        path, usage = _usage(target)
        limits = usage["limits"]
        attempts = usage["attempts"].get(task_id, 0)
        if usage["status"] == "partial":
            raise BudgetExhausted(usage["stop_reason"])
        if limits.get("require_cost") and usage["cost_micros"] is None:
            reason = "Host cost telemetry is unavailable"
        elif usage["submissions"] >= limits["submissions"]:
            reason = "Submission limit reached"
        elif time.time() - usage["started_at"] >= limits["elapsed_seconds"]:
            reason = "Elapsed time limit reached"
        elif attempts >= 2:
            raise BudgetExhausted("Task retry limit reached")
        else:
            usage["attempts"][task_id] = attempts + 1
            usage["submissions"] += 1
            write_json(path, usage)
            return attempts + 1
        usage["status"] = "partial"
        usage["stop_reason"] = reason
        write_json(path, usage)
        raise BudgetExhausted(reason)


def usage_report(target):
    _, usage = _usage(target)
    return usage
