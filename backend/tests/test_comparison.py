import unittest

from data_logic.comparison import (
    build_entry,
    compare,
    explain,
    get_confidence,
    is_stale,
    make_advice,
    pm25_label,
)


def make_result(ground="G", pm25=100, km=0.5, age=10, station="Station"):
    """Build a result shaped like the output of judge() for one ground."""
    return {
        "ground": ground,
        "status": "ok",
        "reading": {"stationName": station, "pm25": pm25,
                    "measuredAt": "2026-12-17T11:50:00Z"},
        "distanceKm": km,
        "ageMinutes": age,
        "reason": "test",
    }


def make_empty(ground="G"):
    """Build a result for a ground with no usable reading."""
    return {"ground": ground, "status": "not_enough_data", "reading": None,
            "distanceKm": None, "ageMinutes": None, "reason": "none"}


class TestConfidence(unittest.TestCase):
    def test_high_when_near_and_fresh(self):
        self.assertEqual(get_confidence(make_result(km=0.3, age=10)), "high")

    def test_medium_when_moderately_far(self):
        self.assertEqual(get_confidence(make_result(km=4, age=45)), "medium")

    def test_low_when_far_and_old(self):
        self.assertEqual(get_confidence(make_result(km=9, age=170)), "low")

    def test_none_when_no_reading(self):
        self.assertEqual(get_confidence(make_empty()), "none")

    def test_boundaries(self):
        self.assertEqual(get_confidence(make_result(km=2, age=30)), "high")      # exactly at the limits
        self.assertEqual(get_confidence(make_result(km=2.1, age=30)), "medium")  # just over NEAR_KM
        self.assertEqual(get_confidence(make_result(km=5, age=60)), "medium")
        self.assertEqual(get_confidence(make_result(km=5, age=61)), "low")       # just over STALE_AFTER_MIN


class TestStaleAndEntry(unittest.TestCase):
    def test_is_stale(self):
        self.assertIs(is_stale(make_result(age=61)), True)
        self.assertIs(is_stale(make_result(age=60)), False)
        self.assertIs(is_stale(make_empty()), False)

    def test_explain_adds_caution_only_for_low(self):
        low = explain(make_result(km=9, age=170), "low")
        high = explain(make_result(km=0.3, age=10), "high")
        self.assertIn("caution", low)
        self.assertNotIn("caution", high)

    def test_build_entry_for_ground_with_no_data(self):
        entry = build_entry(make_empty("X"))
        self.assertIsNone(entry["pm25"])
        self.assertIsNone(entry["lastReported"])
        self.assertEqual(entry["confidence"], "none")

    def test_build_entry_has_last_reported(self):
        entry = build_entry(make_result())
        self.assertEqual(entry["lastReported"], "2026-12-17T11:50:00Z")


class TestCompare(unittest.TestCase):
    def test_trustworthy_reading_beats_lower_but_doubtful_one(self):
        """The hard part: a close fresh 150 should beat a far, stale 140."""
        a = make_result("A", pm25=150, km=0.3, age=5)
        b = make_result("B", pm25=140, km=9, age=170)
        result = compare([b, a])
        self.assertEqual(result["recommended"], "A")
        self.assertEqual([e["ground"] for e in result["grounds"]], ["A", "B"])
        self.assertTrue(any("less reliable" in w for w in result["warnings"]))

    def test_lowest_pm25_wins_within_same_confidence(self):
        a = make_result("A", pm25=120, km=0.5, age=10)
        b = make_result("B", pm25=80, km=0.5, age=10)
        result = compare([a, b])
        self.assertEqual(result["recommended"], "B")
        self.assertEqual(result["overallStatus"], "ok")

    def test_ranks_are_numbered_from_one(self):
        result = compare([make_result("A", pm25=90), make_result("B", pm25=50)])
        self.assertEqual([e["rank"] for e in result["grounds"]], [1, 2])

    def test_close_call_when_equally_trustworthy(self):
        a = make_result("A", pm25=150, km=0.5, age=10)
        b = make_result("B", pm25=145, km=0.5, age=10)
        result = compare([a, b])
        self.assertEqual(result["overallStatus"], "close_call")
        self.assertTrue(any("too close to call" in w for w in result["warnings"]))

    def test_no_close_call_when_gap_is_large(self):
        a = make_result("A", pm25=150, km=0.5, age=10)
        b = make_result("B", pm25=100, km=0.5, age=10)
        self.assertEqual(compare([a, b])["overallStatus"], "ok")

    def test_all_grounds_without_data(self):
        result = compare([make_empty("A"), make_empty("B")])
        self.assertIsNone(result["recommended"])
        self.assertEqual(result["overallStatus"], "not_enough_data")
        self.assertEqual(len(result["grounds"]), 2)

    def test_one_ground_without_data_is_ranked_last_with_warning(self):
        result = compare([make_empty("X"), make_result("A", pm25=90)])
        self.assertEqual(result["recommended"], "A")
        self.assertEqual(result["grounds"][-1]["ground"], "X")
        self.assertTrue(any("X" in w for w in result["warnings"]))

    def test_single_ground(self):
        result = compare([make_result("Only", pm25=70)])
        self.assertEqual(result["recommended"], "Only")
        self.assertEqual(result["overallStatus"], "ok")

    def test_empty_list(self):
        result = compare([])
        self.assertIsNone(result["recommended"])
        self.assertEqual(result["overallStatus"], "not_enough_data")

    def test_zero_pm25_does_not_crash(self):
        result = compare([make_result("A", pm25=0), make_result("B", pm25=0)])
        self.assertIn(result["recommended"], ("A", "B"))

    def test_low_confidence_is_not_recommended(self):
        result = compare([make_result("A", pm25=100, km=9, age=170)])
        self.assertIsNone(result["recommended"])
        self.assertTrue(any("low-confidence" in w for w in result["warnings"]))

    def test_missing_key_raises_key_error(self):
        """Documents current behaviour: a malformed result crashes loudly."""
        with self.assertRaises(KeyError):
            compare([{"ground": "A"}])

class TestAdvice(unittest.TestCase):
    def test_pm25_label_bands(self):
        self.assertEqual(pm25_label(5), "good")
        self.assertEqual(pm25_label(12), "good")        # exactly on a boundary
        self.assertEqual(pm25_label(13), "moderate")
        self.assertEqual(pm25_label(150), "unhealthy")
        self.assertEqual(pm25_label(300), "hazardous")  # above every band

    def test_advice_for_reliable_reading_shows_current_conditions(self):
        result = compare([make_result("A", pm25=40, km=0.5, age=10)])
        self.assertIn("Current air at A", result["advice"])
        self.assertNotIn("Check again", result["advice"])

    def test_advice_for_stale_reading_suggests_recheck(self):
        result = compare([make_result("A", pm25=40, km=1, age=120)])
        self.assertIn("Check again in 60 minutes", result["advice"])

    def test_advice_for_low_confidence_reading_suggests_recheck(self):
        result = compare([make_result("A", pm25=40, km=9, age=20)])
        self.assertIn("Check again", result["advice"])

    def test_advice_when_no_data(self):
        result = compare([make_empty("A"), make_empty("B")])
        self.assertIn("no recommendation can be made", result["advice"])

    def test_make_advice_none(self):
        self.assertIn("no recommendation", make_advice(None))
if __name__ == "__main__":
    unittest.main()