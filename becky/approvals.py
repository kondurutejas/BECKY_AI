"""
Becky — Approval Gate

Every non-read action goes through this single function.
In terminal mode: prompts y/n. Default is DENY.
In server/voice mode (Phase 2+): this will be extended to ask out loud.
"""

from becky.audit_log import log_event


def request_approval(action_description: str) -> bool:
    """
    Ask the user for explicit approval before performing a non-read action.

    Args:
        action_description: Plain-English description of what Becky wants to do.

    Returns:
        True if approved, False if denied.
    """
    print(f"\n⚠️  Becky wants to: {action_description}")
    print("   Approve? [y/N] ", end="", flush=True)

    try:
        answer = input().strip().lower()
    except (EOFError, KeyboardInterrupt):
        answer = ""

    approved = answer in ("y", "yes")

    log_event(
        event_type="approval_request",
        details={
            "action": action_description,
            "approved": approved,
        },
    )

    if approved:
        print("   ✅ Approved.")
    else:
        print("   ❌ Denied (default is deny).")

    return approved
