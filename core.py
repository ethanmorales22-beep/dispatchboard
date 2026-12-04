"""Core domain logic for DispatchBoard.

Pure functions only — no I/O — so the rules that matter (status workflow,
overdue detection, dispatch priority) can be unit-tested in isolation.
"""

from __future__ import annotations

from datetime import datetime, timezone

# The only legal forward path for a shipment. DELAYED is a flag layered on
# top of any in-progress status, not a status of its own.
STATUS_FLOW = ["SCHEDULED", "PICKED_UP", "IN_TRANSIT", "DELIVERED"]
TERMINAL = {"DELIVERED", "CANCELLED"}

PRIORITIES = ("STAT", "URGENT", "ROUTINE")
_PRIORITY_RANK = {name: rank for rank, name in enumerate(PRIORITIES)}


def parse_ts(value: str) -> datetime:
    """Parse an ISO-8601 timestamp, treating a trailing 'Z' as UTC."""
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def can_transition(current: str, new: str) -> bool:
    """A shipment may move one step forward, or be cancelled before delivery."""
    if current in TERMINAL:
        return False
    if new == "CANCELLED":
        return True
    if current not in STATUS_FLOW or new not in STATUS_FLOW:
        return False
    return STATUS_FLOW.index(new) == STATUS_FLOW.index(current) + 1


def is_overdue(shipment: dict, now: datetime | None = None) -> bool:
    """Overdue = pickup window has passed and the shipment was never picked up.

    For time-critical medical freight, a missed pickup window is the failure
    that matters — once the shipment is moving, the courier owns the ETA.
    """
    if shipment["status"] != "SCHEDULED":
        return False
    now = now or datetime.now(timezone.utc)
    return parse_ts(shipment["pickup_by"]) < now


def dispatch_order(shipments: list[dict], now: datetime | None = None) -> list[dict]:
    """Sort the board the way a dispatcher actually reads it:
    overdue first, then STAT before URGENT before ROUTINE, then earliest
    pickup deadline first."""
    now = now or datetime.now(timezone.utc)
    return sorted(
        shipments,
        key=lambda s: (
            not is_overdue(s, now),
            _PRIORITY_RANK.get(s["priority"], len(PRIORITIES)),
            parse_ts(s["pickup_by"]),
        ),
    )


def validate_shipment(data: dict) -> list[str]:
    """Return a list of validation errors (empty list = valid)."""
    errors = []
    for field in ("origin", "destination", "pickup_by"):
        if not data.get(field):
            errors.append(f"{field} is required")
    if data.get("priority", "ROUTINE") not in PRIORITIES:
        errors.append(f"priority must be one of {', '.join(PRIORITIES)}")
    if data.get("pickup_by"):
        try:
            parse_ts(data["pickup_by"])
        except ValueError:
            errors.append("pickup_by must be an ISO-8601 timestamp")
    return errors
