"""FR-002: TICK-YYYYMMDD-XXXX with retry on unique constraint."""

from __future__ import annotations

import random
from datetime import datetime, timezone

from app.models import Ticket


def _candidate_number() -> str:
    day = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = f"{random.randint(0, 9999):04d}"
    return f"TICK-{day}-{suffix}"


def allocate_ticket_number() -> str:
    """Generate a unique ticket number (retry on collision)."""
    for _ in range(25):
        num = _candidate_number()
        if not Ticket.query.filter_by(ticket_number=num).first():
            return num
    raise RuntimeError("Unable to allocate ticket number")
