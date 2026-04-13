"""FR-020 / FR-021 SLA deadlines and at-risk flag."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

RESPONSE_HOURS = {"urgent": 2, "high": 4, "medium": 8, "low": 24}
RESOLUTION_HOURS = {
    "urgent": 24,
    "high": 48,
    "medium": 120,  # 5 days
    "low": 240,  # 10 days
}

SLA_AT_RISK_BEFORE_RESOLUTION_HOURS = 1


def apply_sla_deadlines(
    priority: str, base_time: datetime | None = None
) -> tuple[datetime, datetime]:
    """Return (response_due, resolution_due) from base_time (UTC)."""
    base = base_time or datetime.now(timezone.utc)
    if base.tzinfo is None:
        base = base.replace(tzinfo=timezone.utc)
    rh = RESPONSE_HOURS[priority]
    res_h = RESOLUTION_HOURS[priority]
    return base + timedelta(hours=rh), base + timedelta(hours=res_h)


def is_sla_at_risk(now: datetime, resolution_due: datetime | None) -> bool:
    """FR-021: highlight when resolution due within 1 hour or overdue (not yet breached)."""
    if resolution_due is None:
        return False
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    if resolution_due.tzinfo is None:
        resolution_due = resolution_due.replace(tzinfo=timezone.utc)
    window_start = resolution_due - timedelta(hours=SLA_AT_RISK_BEFORE_RESOLUTION_HOURS)
    return window_start <= now <= resolution_due


def is_sla_breached(now: datetime, resolution_due: datetime | None) -> bool:
    if resolution_due is None:
        return False
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    if resolution_due.tzinfo is None:
        resolution_due = resolution_due.replace(tzinfo=timezone.utc)
    return now > resolution_due
