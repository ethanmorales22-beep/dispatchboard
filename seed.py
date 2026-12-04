"""Load fictional demo shipments so the board isn't empty on first run."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import db

BASE = Path(__file__).parent


def iso(hours_from_now: float) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=hours_from_now)).isoformat()


DEMO = [
    # One deliberately overdue STAT run — the board should surface it first.
    dict(origin="Andover, MA", destination="Boston, MA (hospital)",
         priority="STAT", pickup_by=iso(-1.5), driver=None,
         notes="Demo: missed pickup window — flagged overdue."),
    dict(origin="Andover, MA", destination="Worcester, MA",
         priority="STAT", pickup_by=iso(0.75), driver="Demo Driver A",
         notes="Demo: time-critical medical freight."),
    dict(origin="Framingham, MA", destination="Providence, RI",
         priority="URGENT", pickup_by=iso(2), driver="Demo Driver B", notes=""),
    dict(origin="Methuen, MA", destination="Boston, MA",
         priority="ROUTINE", pickup_by=iso(5), driver=None, notes=""),
    dict(origin="Salem, NH", destination="Andover, MA",
         priority="ROUTINE", pickup_by=iso(8), driver="Demo Driver C", notes=""),
]


if __name__ == "__main__":
    conn = db.connect(BASE / "dispatchboard.db")
    for row in DEMO:
        db.create_shipment(conn, row)
    print(f"Seeded {len(DEMO)} demo shipments.")
