"""Bounded input and conservative secret detection before host transfer."""

import json
import re

from bsa.artifacts import ArtifactError
from bsa.snapshot import nonsymlink_path

SECRET_MARKERS = re.compile(
    r"(?i)(?:BSA_SYNTHETIC_TOKEN_[A-Z0-9_]+|-----BEGIN [^-\r\n]*PRIVATE KEY-----"
    r"|\b(?:api[_-]?key|api[_-]?token|password|client[_-]?secret|access[_-]?token)"
    r"\s*[:=]\s*['\"][^'\"\r\n]{4,}['\"]"
    r"|\bAuthorization\s*:\s*Bearer\s+[A-Za-z0-9_./+=-]{8,})"
)
MAX_RESULT_BYTES = 1024 * 1024


def has_sensitive_text(text):
    return SECRET_MARKERS.search(text) is not None


def require_screened(value):
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            stack.extend(item.keys())
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
        elif isinstance(item, str) and has_sensitive_text(item):
            raise ArtifactError("Potential credential in a data field")


def read_host_payload(path):
    path = nonsymlink_path(path)
    if not path.is_file():
        raise ArtifactError("Expected a regular host result file")
    with path.open("rb") as handle:
        raw = handle.read(MAX_RESULT_BYTES + 1)
    if len(raw) > MAX_RESULT_BYTES:
        raise ArtifactError("Host result exceeds the byte limit")
    try:
        value = json.loads(raw)
    except (ValueError, RecursionError):
        raise ArtifactError("Invalid host JSON") from None
    require_screened(value)
    return value
