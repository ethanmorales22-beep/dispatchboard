"""Unit tests for the DispatchBoard domain rules. Run: python3 -m unittest discover tests -v"""

import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import core  # noqa: E402

NOW = datetime(2026, 10, 26, 12, 0, tzinfo=timezone.utc)


def shipment(**overrides):
    base = dict(
        id=1, origin="A", destination="B", priority="ROUTINE",
        status="SCHEDULED", driver=None,
        pickup_by=(NOW + timedelta(hours=2)).isoformat(), notes="",
    )
    base.update(overrides)
    return base


class TestTransitions(unittest.TestCase):
    def test_forward_one_step_ok(self):
        self.assertTrue(core.can_transition("SCHEDULED", "PICKED_UP"))
        self.assertTrue(core.can_transition("IN_TRANSIT", "DELIVERED"))

    def test_skipping_a_step_rejected(self):
        self.assertFalse(core.can_transition("SCHEDULED", "IN_TRANSIT"))

    def test_no_moves_after_delivery(self):
        self.assertFalse(core.can_transition("DELIVERED", "CANCELLED"))

    def test_cancel_before_delivery_ok(self):
        self.assertTrue(core.can_transition("PICKED_UP", "CANCELLED"))


class TestOverdue(unittest.TestCase):
    def test_missed_pickup_window_is_overdue(self):
        s = shipment(pickup_by=(NOW - timedelta(minutes=1)).isoformat())
        self.assertTrue(core.is_overdue(s, NOW))

    def test_picked_up_shipment_is_never_overdue(self):
        s = shipment(status="IN_TRANSIT",
                     pickup_by=(NOW - timedelta(hours=3)).isoformat())
        self.assertFalse(core.is_overdue(s, NOW))


class TestDispatchOrder(unittest.TestCase):
    def test_overdue_stat_beats_everything(self):
        overdue = shipment(id=1, priority="ROUTINE",
                           pickup_by=(NOW - timedelta(hours=1)).isoformat())
        stat = shipment(id=2, priority="STAT")
        routine = shipment(id=3, priority="ROUTINE")
        ordered = core.dispatch_order([routine, stat, overdue], NOW)
        self.assertEqual([s["id"] for s in ordered], [1, 2, 3])


class TestValidation(unittest.TestCase):
    def test_missing_fields_reported(self):
        errors = core.validate_shipment({})
        self.assertEqual(len(errors), 3)

    def test_bad_priority_reported(self):
        errors = core.validate_shipment(
            {"origin": "A", "destination": "B",
             "pickup_by": NOW.isoformat(), "priority": "WHENEVER"})
        self.assertEqual(len(errors), 1)


if __name__ == "__main__":
    unittest.main()
