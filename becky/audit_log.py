"""
Becky — Audit Log

Append-only JSONL log of every tool call, approval, and model choice.
No secrets or full file contents are ever logged.
"""

import json
import datetime
from pathlib import Path

from becky.config import AUDIT_LOG_FILE


def log_event(event_type: str, details: dict | None = None) -> None:
    """
    Write one JSON line to the audit log.

    Args:
        event_type: Short label like "tool_call", "approval_request", "model_choice".
        details: Dict of relevant info (no secrets, no full file bodies).
    """
    entry = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "event": event_type,
        "details": details or {},
    }

    # Ensure the log directory exists
    AUDIT_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(AUDIT_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
