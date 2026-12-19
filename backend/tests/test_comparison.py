import unittest

from data_logic.comparison import compare


def result(name, pm25, km, age, station=1):
    reading = {"stationId": station, "stationName": f"S{station}", "pm25": pm25, "lat": 13.0, "lon": 80.2,
               "measuredAt": "2026-12-18T10:00:00+00:00"}
    return {"ground": name, "status": "ok", "reading": reading, "distanceKm": km, "ageMinutes": age, "fromYouKm": 1}


class Compare(unittest.TestCase):
    def test_cleanest_reliable_ground_wins_even_if_not_closest(self):
        out = compare([result("A", 60, 1.0, 20, 1), result("B", 30, 5.5, 100, 2)])  # high vs medium
        self.assertEqual(out["recommended"], "B")
        self.assertEqual(out["verdict"], "go")

    def test_low_confidence_never_beats_reliable_but_is_mentioned(self):
        out = compare([result("Near", 155, 2.0, 40, 1), result("Far", 35, 8.0, 40, 2)])
        self.assertEqual(out["recommended"], "Near")
        self.assertEqual(out["cleanerButLessCertain"], "Far")
        self.assertEqual(out["verdict"], "avoid")
        self.assertIn("Not a good time", out["summary"])

    def test_age_under_two_hours_does_not_lower_confidence(self):
        out = compare([result("A", 40, 2.0, 110)])
        self.assertEqual(out["grounds"][0]["confidence"], "high")
        self.assertEqual(out["verdict"], "caution")

    def test_station_position_is_returned_for_the_map(self):
        entry = compare([result("A", 20, 1.0, 10)])["grounds"][0]
        self.assertEqual((entry["stationLat"], entry["stationLon"]), (13.0, 80.2))

    def test_only_low_confidence_means_no_recommendation(self):
        out = compare([result("A", 20, 9.0, 30)])
        self.assertIsNone(out["recommended"])
        self.assertEqual(out["verdict"], "unknown")


if __name__ == "__main__":
    unittest.main()
