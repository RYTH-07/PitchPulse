"""service.find with the weather step: it adds information and must never break or change the PM2.5 answer."""
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

import service

GROUNDS = [{"name": "G1", "lat": 13.0, "lon": 80.2, "id": 1, "locality": "X", "details": {}, "cricket": True,
            "private": False, "fromYouKm": 1.0}]
READINGS = [{"stationId": 7, "stationName": "S", "lat": 13.0, "lon": 80.2, "pm25": 20.0,
             "measuredAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}]
CONDITIONS = {"pm10": 50.0, "ozone": 80.0, "no2": 20.0, "temperatureC": 30.0, "humidity": 60.0, "windKmh": 10.0,
              "precipMm": 0.0, "heatIndexC": 31.0, "measuredAt": None, "source": "Open-Meteo"}


def run(conditions):
    fake_cached = lambda key, ttl, fetch, refresh=False: fetch()
    with patch.object(service.cache, "cached", fake_cached), \
         patch.object(service.places, "discover", lambda *a: GROUNDS), \
         patch.object(service.places, "name_of", lambda *a: "Chennai"), \
         patch.object(service, "fetch_readings", lambda *a, **k: READINGS), \
         patch.object(service, "fetch_conditions", conditions), \
         patch("builtins.print"):
        return service.find(13.0, 80.2, 5, "key")


class FindWithConditions(unittest.TestCase):
    def test_conditions_score_and_explanation_are_added(self):
        out = run(lambda *a, **k: CONDITIONS)
        self.assertTrue(out["conditions"]["available"])
        self.assertIsNotNone(out["grounds"][0]["playScore"])
        self.assertIn("steps", out["explain"])

    def test_weather_failure_does_not_break_the_answer(self):
        def boom(*a, **k):
            raise OSError("down")
        out = run(boom)
        self.assertEqual(out["conditions"], {"available": False})
        self.assertEqual(out["recommended"], "G1")

    def test_weather_does_not_change_the_decision(self):
        with_weather, without = run(lambda *a, **k: CONDITIONS), run(lambda *a, **k: (_ for _ in ()).throw(OSError()))
        for key in ("recommended", "verdict", "summary", "advice", "warnings"):
            self.assertEqual(with_weather[key], without[key], key)


if __name__ == "__main__":
    unittest.main()
