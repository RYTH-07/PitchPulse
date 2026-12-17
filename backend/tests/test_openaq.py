"""Tests for data_logic/openaq.py. All OpenAQ responses are faked."""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from data_logic import openaq

NOW = datetime.now(timezone.utc)
FRESH = NOW.strftime("%Y-%m-%dT%H:%M:%SZ")
OLD = (NOW - timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")


def station(station_id=1, last=FRESH, coordinates=None):
    return {"id": station_id, "name": "Station A",
            "coordinates": coordinates or {"latitude": 13.08, "longitude": 80.27},
            "sensors": [{"id": 10, "parameter": {"name": "pm25"}}],
            "datetimeLast": {"utc": last}}


def item(value=42.0, utc=FRESH):
    return {"sensorsId": 10, "value": value, "datetime": {"utc": utc}}


def fetch(stations, latest):
    """Run fetch_readings with fake data. An exception in `latest` or `stations` is raised."""
    def fake_get(path, key):
        answer = stations if path.startswith("/locations?") else latest
        if isinstance(answer, dict):  # different answer for each station id
            answer = answer[int(path.split("/")[2])]
        if isinstance(answer, Exception):
            raise answer
        return answer

    with patch.object(openaq, "_get", fake_get), patch("builtins.print"):
        return openaq.fetch_readings("fake-key", (13.04, 80.25))


class FetchReadings(unittest.TestCase):
    def test_01_valid_reading(self):
        self.assertEqual(fetch([station()], [item()])[0]["pm25"], 42.0)

    def test_02_missing_value(self):
        self.assertEqual(fetch([station()], [item(None)]), [])

    def test_03_negative_value(self):
        self.assertEqual(fetch([station()], [item(-999)]), [])

    def test_04_boolean_or_non_numeric_value(self):
        for bad in (True, "42", float("nan"), float("inf")):
            self.assertEqual(fetch([station()], [item(bad)]), [], bad)

    def test_05_missing_timestamp(self):
        self.assertEqual(fetch([station()], [{"sensorsId": 10, "value": 42}]), [])

    def test_06_malformed_timestamp(self):
        self.assertEqual(fetch([station()], [item(utc="yesterday")]), [])
        self.assertEqual(fetch([station(last="junk")], [item()]), [])

    def test_07_missing_coordinates(self):
        broken = station()
        del broken["coordinates"]
        self.assertEqual(fetch([broken], [item()]), [])

    def test_08_invalid_coordinates(self):
        for bad in ({"latitude": 999, "longitude": 80}, {"latitude": "13", "longitude": 80}):
            self.assertEqual(fetch([station(coordinates=bad)], [item()]), [], bad)

    def test_09_stale_station(self):
        self.assertEqual(fetch([station(last=OLD)], [item(utc=OLD)]), [])

    def test_10_one_station_fails(self):
        readings = fetch([station(1), station(2)], {1: TimeoutError("slow"), 2: [item()]})
        self.assertEqual([r["stationId"] for r in readings], [2])

    def test_11_station_list_failure_is_raised(self):
        with self.assertRaises(TimeoutError):
            fetch(TimeoutError("slow"), [])

    def test_12_empty_response(self):
        self.assertEqual(fetch([], []), [])
        self.assertEqual(fetch([station()], []), [])

    def test_13_output_fields_and_types(self):
        reading = fetch([station()], [item()])[0]
        types = {"stationId": int, "stationName": str, "lat": float, "lon": float,
                 "pm25": float, "measuredAt": str}
        self.assertEqual(set(reading), set(types))
        for field, kind in types.items():
            self.assertIsInstance(reading[field], kind, field)


if __name__ == "__main__":
    unittest.main()
