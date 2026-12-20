"""Tests for data_logic/conditions.py. All Open-Meteo responses are faked."""
import unittest
from unittest.mock import patch

from data_logic import conditions


def air(**values):
    return {"time": "2026-12-19T13:00", "pm10": 60.0, "ozone": 90.0, "nitrogen_dioxide": 20.0, **values}


def weather(**values):
    return {"time": "2026-12-19T13:15", "temperature_2m": 32.0, "relative_humidity_2m": 70.0,
            "wind_speed_10m": 12.0, "precipitation": 0.0, **values}


def fetch(air_reply, weather_reply):
    """Run fetch_conditions with fake replies. An exception in a reply is raised."""
    def fake_current(url, params):
        reply = air_reply if url == conditions.AIR_URL else weather_reply
        if isinstance(reply, Exception):
            raise reply
        return reply

    with patch.object(conditions, "_current", fake_current), patch("builtins.print"):
        return conditions.fetch_conditions(13.04, 80.25)


class HeatIndex(unittest.TestCase):
    def test_cool_weather_is_just_the_temperature(self):
        self.assertEqual(conditions.heat_index_c(20, 50), 20)

    def test_hot_and_humid_feels_hotter(self):
        self.assertTrue(39 <= conditions.heat_index_c(32, 70) <= 42)  # NWS table: 90 F at 70% is about 105 F

    def test_never_below_the_air_temperature(self):
        for temp, humidity in [(27, 10), (30, 5), (40, 5), (35, 20)]:
            self.assertGreaterEqual(conditions.heat_index_c(temp, humidity), temp)


class FetchConditions(unittest.TestCase):
    def test_01_valid_reply(self):
        got = fetch(air(), weather())
        self.assertEqual((got["pm10"], got["ozone"], got["no2"]), (60.0, 90.0, 20.0))
        self.assertEqual((got["temperatureC"], got["humidity"], got["windKmh"], got["precipMm"]), (32.0, 70.0, 12.0, 0.0))
        self.assertAlmostEqual(got["heatIndexC"], 40.4, delta=1.5)

    def test_02_time_is_the_older_of_the_two_as_utc(self):
        self.assertEqual(fetch(air(), weather())["measuredAt"], "2026-12-19T13:00:00+00:00")

    def test_03_bad_values_become_none(self):
        got = fetch(air(pm10=None, ozone="90", nitrogen_dioxide=float("nan")), weather(temperature_2m=True, wind_speed_10m=-5))
        for field in ("pm10", "ozone", "no2", "temperatureC", "windKmh"):
            self.assertIsNone(got[field], field)
        self.assertIsNone(got["heatIndexC"])

    def test_04_missing_fields_become_none(self):
        got = fetch({"time": "2026-12-19T13:00"}, {})
        self.assertIsNone(got["pm10"])
        self.assertIsNone(got["measuredAt"] and got["pm10"])
        self.assertIsNone(got["heatIndexC"])

    def test_05_one_source_down_keeps_the_other(self):
        got = fetch(TimeoutError("slow"), weather())
        self.assertIsNone(got["pm10"])
        self.assertEqual(got["temperatureC"], 32.0)
        got = fetch(air(), ValueError("junk"))
        self.assertEqual(got["pm10"], 60.0)
        self.assertIsNone(got["temperatureC"])

    def test_06_both_down_is_raised(self):
        with self.assertRaises(OSError):
            fetch(TimeoutError("slow"), TimeoutError("slow"))

    def test_07_malformed_time_is_ignored(self):
        self.assertIsNone(fetch(air(time="junk"), weather(time=None))["measuredAt"])

    def test_08_unexpected_body_is_an_error(self):
        class Body:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, *a): return b'{"error": true}'
        with patch.object(conditions.urllib.request, "urlopen", lambda *a, **k: Body()):
            with self.assertRaises(ValueError):
                conditions._current(conditions.AIR_URL, {})

    def test_09_cached_copy_is_used(self):
        calls = []
        def fake_cached(key, ttl, fetch_fn, refresh=False):
            calls.append((key, ttl, refresh))
            return {"stored": True}
        got = conditions.fetch_conditions(13.04, 80.25, cached=fake_cached, refresh=True)
        self.assertEqual(got, {"stored": True})
        self.assertEqual(calls, [("conditions:13.04,80.25", conditions.CONDITIONS_TTL, True)])


if __name__ == "__main__":
    unittest.main()
