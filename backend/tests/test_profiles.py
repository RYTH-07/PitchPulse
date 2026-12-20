import unittest

from data_logic.comparison import compare
from data_logic.profiles import PROFILES, get_profile, verdict_for_value
from tests.test_comparison import result


class Profiles(unittest.TestCase):
    def test_same_air_is_judged_differently_per_activity(self):
        out = compare([result("A", 40, 1.0, 20)])
        views = out["profiles"]
        self.assertEqual(views["casual"]["verdict"], "caution")      # 40 > 35
        self.assertEqual(views["match"]["verdict"], "caution")       # 25 < 40 <= 45
        self.assertEqual(views["sensitive"]["verdict"], "avoid")     # 40 > 25
        self.assertEqual(views["fitness"]["verdict"], "avoid")       # 40 > 35
        self.assertIn("juniors", views["sensitive"]["summary"].lower())

    def test_default_profile_keeps_the_original_verdicts(self):
        for pm25, expected in [(12, "go"), (35, "go"), (36, "caution"), (55, "caution"), (56, "avoid")]:
            out = compare([result("A", pm25, 1.0, 20)])
            self.assertEqual(out["verdict"], expected, pm25)
            self.assertEqual(out["profiles"]["practice"]["verdict"], expected, pm25)

    def test_every_ground_gets_a_fit_for_every_profile(self):
        out = compare([result("A", 10, 1.0, 20, 1), result("B", 30, 2.0, 20, 2)])
        for entry in out["grounds"]:
            self.assertEqual(set(entry["fit"]), set(PROFILES))
        by_name = {e["ground"]: e["fit"] for e in out["grounds"]}
        self.assertEqual(by_name["A"]["sensitive"], "go")
        self.assertEqual(by_name["B"]["sensitive"], "avoid")
        self.assertEqual(by_name["B"]["practice"], "go")

    def test_profiles_never_change_the_ranking(self):
        out = compare([result("A", 60, 1.0, 20, 1), result("B", 30, 5.5, 100, 2)])
        self.assertEqual([e["ground"] for e in out["grounds"]], ["B", "A"])

    def test_no_data_means_unknown_for_every_profile(self):
        out = compare([{"ground": "A", "status": "not_enough_data", "reading": None, "distanceKm": None,
                        "ageMinutes": None, "fromYouKm": 1}])
        self.assertTrue(all(v["verdict"] == "unknown" for v in out["profiles"].values()))

    def test_stale_reading_is_never_a_plain_go(self):
        self.assertEqual(verdict_for_value(5, get_profile("casual"), stale=True), "caution")

    def test_unknown_id_falls_back_to_default(self):
        self.assertEqual(get_profile("nonsense"), PROFILES["practice"])


if __name__ == "__main__":
    unittest.main()
