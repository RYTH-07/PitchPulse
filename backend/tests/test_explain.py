import unittest

from data_logic import explain, scoring
from data_logic.comparison import compare
from data_logic.profiles import PROFILES

from tests.test_comparison import result


def full(results, conditions=None):
    out = compare(results)
    scoring.attach(out, conditions)
    return explain.attach(out, conditions)


class Explain(unittest.TestCase):
    def test_winner_and_losers_are_explained(self):
        out = full([result("A", 20, 1.0, 20, 1), result("B", 30, 2.0, 20, 2)])
        text = out["explain"]
        self.assertIn("A", [s["detail"] for s in text["steps"] if s["title"] == "Winner"][0])
        self.assertEqual([l["ground"] for l in text["lost"]], ["B"])
        self.assertEqual(text["lost"][0]["gapFromBest"], 10)
        self.assertIn("higher than A", text["lost"][0]["reason"])

    def test_freshness_is_exposed_against_the_stale_limit(self):
        out = full([result("A", 20, 1.0, 60, 1), result("B", 30, 2.0, 150, 2)])
        fresh = {f["ground"]: f for f in out["explain"]["freshness"]}
        self.assertFalse(fresh["A"]["stale"])
        self.assertTrue(fresh["B"]["stale"])
        self.assertEqual(fresh["A"]["usedPercent"], 50)
        self.assertEqual(fresh["B"]["usedPercent"], 100)

    def test_checks_follow_the_confidence_rules(self):
        entry = full([result("A", 20, 5.0, 130, 1)])["grounds"][0]
        status = {c["name"]: c["status"] for c in entry["checks"]}
        self.assertEqual(status["Station distance"], "warn")
        self.assertEqual(status["Reading age"], "fail")

    def test_verdict_rules_follow_each_profile(self):
        rules = full([result("A", 20, 1.0, 20, 1)])["explain"]["verdictRules"]
        self.assertEqual(set(rules), set(PROFILES))
        for pid, profile in PROFILES.items():
            self.assertIn(f"up to {profile['goMax']}", rules[pid])
            self.assertIn(f"Avoid: above {profile['avoidAbove']}", rules[pid])

    def test_no_recommendation_is_still_explained(self):
        out = full([result("A", 20, 9.0, 30, 1)])
        self.assertIsNone(out["recommended"])
        self.assertEqual(out["explain"]["lost"], [])
        self.assertTrue(out["explain"]["steps"])

    def test_empty_ground_list_does_not_crash(self):
        out = full([])
        self.assertEqual(out["explain"]["freshness"], [])

    def test_data_quality_says_when_weather_is_missing(self):
        quality = full([result("A", 20, 1.0, 20, 1)], None)["explain"]["dataQuality"]
        self.assertTrue(any("could not be loaded" in line for line in quality))

    def test_explaining_never_changes_the_decision(self):
        results = [result("A", 60, 1.0, 20, 1), result("B", 30, 5.5, 100, 2)]
        plain = compare(results)
        explained = full(results)
        for key in ("recommended", "verdict", "summary", "advice", "warnings", "cleanerButLessCertain"):
            self.assertEqual(plain[key], explained[key], key)
        self.assertEqual([g["ground"] for g in plain["grounds"]], [g["ground"] for g in explained["grounds"]])


if __name__ == "__main__":
    unittest.main()
