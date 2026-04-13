"""FR-012: Valid status transitions."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

VALID_TRANSITIONS: dict[str, list[str]] = {
    "open": ["assigned", "closed"],
    "assigned": ["in_progress", "closed"],
    "in_progress": ["waiting", "resolved", "closed"],
    "waiting": ["in_progress"],
    "resolved": ["closed", "reopened"],
    "closed": ["reopened"],
    "reopened": ["in_progress"],
}

REOPEN_WINDOW_DAYS = 7


def is_transition_allowed(
    from_status: str, to_status: str, closed_at: datetime | None
) -> tuple[bool, str | None]:
    if from_status not in VALID_TRANSITIONS:
        return False, "invalid_current_status"
    if to_status not in VALID_TRANSITIONS[from_status]:
        return False, "invalid_transition"
    if from_status == "closed" and to_status == "reopened":
        if closed_at is None:
            return False, "missing_closed_at"
        now = datetime.now(timezone.utc)
        if closed_at.tzinfo is None:
            closed_at = closed_at.replace(tzinfo=timezone.utc)
        if now - closed_at > timedelta(days=REOPEN_WINDOW_DAYS):
            return False, "reopen_window_expired"
    return True, None
