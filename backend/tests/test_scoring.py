import unittest

from data_logic import scoring

CALM = {"heatIndexC": 24.0, "pm10": 30.0, "ozone": 60.0, "no2": 20.0, "precipMm": 0.0, "windKmh": 10.0}


class Points(unittest.TestCase):
    def test_straight_line_between_breakpoints(self):
        self.assertEqual(scoring.points("pm25", 12), 85)
        self.assertAlmostEqual(scoring.points("pm25", 23.5), 72.5)  # halfway between 85 and 60

    def test_outside_the_curve_uses_the_end_points(self):
        self.assertEqual(scoring.points("pm25", -1), 100)
        self.assertEqual(scoring.points("pm25", 9999), 0)

    def test_every_curve_is_sorted_and_stays_in_range(self):
        for name, pairs in scoring.CURVES.items():
            xs = [x for x, _ in pairs]
            self.assertEqual(xs, sorted(xs), name)
            self.assertTrue(all(0 <= y <= 100 for _, y in pairs), name)

    def test_weights_add_up_to_one(self):
        self.assertAlmostEqual(sum(f[3] for f in scoring.FACTORS), 1.0)


class PlayScore(unittest.TestCase):
    def test_clean_calm_day_is_good(self):
        score = scoring.play_score(8, CALM)
        self.assertEqual(score["label"], "Good")
        self.assertGreaterEqual(score["value"], 90)
        self.assertEqual(score["missing"], [])
        self.assertIsNone(score["limitedBy"])

    def test_no_pm25_means_no_score(self):
        self.assertIsNone(scoring.play_score(None, CALM))

    def test_cleaner_air_never_scores_lower(self):
        values = [scoring.play_score(pm, CALM)["value"] for pm in (5, 12, 30, 55, 100, 200, 300)]
        self.assertEqual(values, sorted(values, reverse=True))

    def test_one_bad_factor_caps_the_score(self):
        scorching = {**CALM, "heatIndexC": 55.0}
        score = scoring.play_score(5, scorching)
        self.assertLessEqual(score["value"], scoring.CAP_SCORE)
        self.assertEqual(score["limitedBy"], "Heat")

    def test_ozone_changes_the_answer_when_pm25_does_not(self):
        smoggy = {**CALM, "ozone": 220.0}
        self.assertLess(scoring.play_score(10, smoggy)["value"], scoring.play_score(10, CALM)["value"])

    def test_missing_conditions_use_pm25_only_and_say_so(self):
        score = scoring.play_score(10, None)
        self.assertEqual([f["key"] for f in score["factors"]], ["pm25"])
        self.assertEqual(len(score["missing"]), 6)
        self.assertEqual(score["factors"][0]["weight"], 1.0)

    def test_partial_conditions_rescale_the_weights(self):
        score = scoring.play_score(10, {"windKmh": 10.0})
        self.assertAlmostEqual(sum(f["weight"] for f in score["factors"]), 1.0, delta=0.02)
        self.assertIn("Ozone", score["missing"])

    def test_attach_adds_scores_and_conditions_without_touching_the_ranking(self):
        grounds = [{"ground": "A", "pm25": 10, "rank": 1}, {"ground": "B", "pm25": None, "rank": 2}]
        result = scoring.attach({"grounds": grounds}, CALM)
        self.assertEqual([g["rank"] for g in result["grounds"]], [1, 2])
        self.assertIsNotNone(result["grounds"][0]["playScore"])
        self.assertIsNone(result["grounds"][1]["playScore"])
        self.assertTrue(result["conditions"]["available"])
        self.assertEqual(scoring.attach({"grounds": []}, None)["conditions"], {"available": False})


if __name__ == "__main__":
    unittest.main()
