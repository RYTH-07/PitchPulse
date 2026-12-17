import unittest
from datetime import datetime, timedelta, timezone

from data_logic.rules import judge

NOW = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)
GROUND = {"name": "G", "lat": 13.0, "lon": 80.2}


def reading(minutes_old, lat=13.0, pm25=40):
    return {"stationName": "S", "lat": lat, "lon": 80.2, "pm25": pm25,
            "measuredAt": (NOW - timedelta(minutes=minutes_old)).isoformat()}


class Rules(unittest.TestCase):
    def status(self, *readings):
        return judge(GROUND, list(readings), NOW)["status"]

    def test_fresh(self):
        self.assertEqual(self.status(reading(10)), "ok")

    def test_stale_far_missing_negative(self):
        for bad in [(reading(500),), (reading(10, lat=13.5),), (), (reading(10, pm25=-999),)]:
            self.assertEqual(self.status(*bad), "not_enough_data")


if __name__ == "__main__":
    unittest.main()
