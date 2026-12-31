import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sot_pkg import leases, schema_check


class TestTimestampCompatibility(unittest.TestCase):
    def timestamp_errors(self, value):
        event = {"event_id": "evt-0001", "timestamp": value}
        errors, _ = schema_check.validate({"errors": [], "events": [], "entities": {}, "bindings": {}, "input_sets": {}, "views": {}, "issues": []}, new_events=[event])
        return [e for e in errors if "bad timestamp" in e], event

    def test_utc_and_offset_event_timestamps(self):
        for value in (
            "2027-06-15T10:00:00Z",
            "2027-06-15T10:00:00.123456Z",
            "2027-06-15T10:00:00+00:00",
            "2027-06-15T04:00:00-06:00",
        ):
            with self.subTest(value=value):
                errors, event = self.timestamp_errors(value)
                self.assertEqual(errors, [])
                self.assertEqual(event["timestamp"], value)

    def test_invalid_event_timestamps_remain_rejected(self):
        for value in ("", "Z", "not-a-date", "2027-99-15T10:00:00Z",
                      "2027-06-15T10:00:00ZZ", None, 123):
            with self.subTest(value=value):
                errors, _ = self.timestamp_errors(value)
                self.assertEqual(len(errors), 1)

    def test_lease_utc_timestamp(self):
        parsed = leases._parse_iso_dt("2027-06-15T10:00:00Z")
        self.assertEqual(parsed, dt.datetime(2027, 6, 15, 10, tzinfo=dt.timezone.utc))
        self.assertIsNone(leases._parse_iso_dt("not-a-dateZ"))


if __name__ == "__main__":
    unittest.main()
