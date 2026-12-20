import unittest
from datetime import datetime, timezone

from data_logic.forecast import advise, best_windows, build_hours, forecast_view
from data_logic.profiles import PROFILES

NOW = datetime(2026, 12, 19, 12, 30, tzinfo=timezone.utc)   # 18:00 in India (UTC+5:30)
OFFSET = 19800
START = (int(NOW.timestamp()) + OFFSET) // 3600 * 3600 - OFFSET   # forecast hours follow the local clock


def responses(pm, rain=None, day=None):
    times = [START + i * 3600 for i in range(len(pm))]
    air = {"utc_offset_seconds": OFFSET, "hourly": {"time": times, "pm2_5": pm}}
    local_hour = lambda t: ((t + OFFSET) // 3600) % 24
    wx = {"utc_offset_seconds": OFFSET, "hourly": {
        "time": times, "temperature_2m": [25] * len(pm),
        "precipitation_probability": rain or [0] * len(pm),
        "is_day": day or [1 if 6 <= local_hour(t) < 19 else 0 for t in times]}}
    return air, wx


class Forecast(unittest.TestCase):
    def test_hours_start_at_the_current_hour_and_use_local_time(self):
        air, wx = responses([30] * 60)
        out = build_hours(air, wx, NOW)
        self.assertEqual(len(out["hours"]), 48)
        self.assertEqual(out["hours"][0]["t"], START)
        self.assertEqual(out["hours"][0]["hour"], 18)           # 12:30 UTC is 18:00 local
        self.assertEqual(out["hours"][0]["dayLabel"], "Today")
        self.assertEqual(out["hours"][6]["dayLabel"], "Tomorrow")

    def test_broken_values_are_skipped(self):
        air, wx = responses([30, None, "x", 20])
        self.assertEqual(len(build_hours(air, wx, NOW)["hours"]), 2)

    def test_best_window_is_the_cleanest_daylight_run(self):
        # local 18:00 start; tomorrow 06:00 is index 12. Make tomorrow 8-10 AM (index 14,15) the cleanest.
        pm = [60] * 48
        pm[14], pm[15] = 8, 9
        air, wx = responses(pm)
        hours = build_hours(air, wx, NOW)["hours"]
        best = best_windows(hours, PROFILES["practice"])[0]
        self.assertEqual((best["dayLabel"], best["startHour"], best["endHour"]), ("Tomorrow", 8, 10))
        self.assertEqual(best["avgPm25"], 8.5)
        self.assertEqual(best["verdict"], "go")

    def test_night_hours_are_never_chosen(self):
        pm = [60] * 48
        pm[4], pm[5] = 1, 1          # 22:00-23:59 local, clean but dark
        air, wx = responses(pm)
        for w in best_windows(build_hours(air, wx, NOW)["hours"], PROFILES["practice"]):
            self.assertTrue(6 <= w["startHour"] < 19)

    def test_rainy_hours_are_skipped(self):
        pm = [60] * 48
        pm[14], pm[15] = 5, 5
        rain = [0] * 48
        rain[15] = 80
        air, wx = responses(pm, rain)
        best = best_windows(build_hours(air, wx, NOW)["hours"], PROFILES["practice"])[0]
        self.assertNotEqual((best["dayLabel"], best["startHour"]), ("Tomorrow", 8))

    def test_alternatives_do_not_overlap(self):
        air, wx = responses([20 + (i % 7) for i in range(48)])
        wins = best_windows(build_hours(air, wx, NOW)["hours"], PROFILES["practice"])
        spans = [(w["start"], w["end"]) for w in wins]
        for i, a in enumerate(spans):
            for b in spans[i + 1:]:
                self.assertTrue(a[1] <= b[0] or b[1] <= a[0])

    def test_longer_sessions_need_longer_windows(self):
        air, wx = responses([30] * 48)
        hours = build_hours(air, wx, NOW)["hours"]
        self.assertEqual(best_windows(hours, PROFILES["match"])[0]["hours"], 3)
        self.assertEqual(best_windows(hours, PROFILES["fitness"])[0]["hours"], 1)

    def test_no_window_when_it_rains_all_day(self):
        air, wx = responses([20] * 48, rain=[90] * 48)
        view = forecast_view(0, 0, NOW, fetch=lambda *_: build_hours(air, wx, NOW))
        self.assertEqual(view["profiles"]["practice"]["windows"], [])
        self.assertIn("No dry daylight", view["profiles"]["practice"]["headline"])

    def test_heavy_pollution_says_so(self):
        air, wx = responses([120] * 48)
        hours = build_hours(air, wx, NOW)["hours"]
        out = advise(best_windows(hours, PROFILES["practice"]), hours, PROFILES["practice"])
        self.assertIn("No good time", out["headline"])

    def test_view_has_every_profile(self):
        air, wx = responses([30] * 48)
        view = forecast_view(13.0, 80.2, NOW, fetch=lambda *_: build_hours(air, wx, NOW))
        self.assertEqual(set(view["profiles"]), set(PROFILES))

    def test_works_without_weather_data(self):
        air, _ = responses([30] * 48)
        out = build_hours(air, None, NOW)
        self.assertFalse(out["hasWeather"])
        self.assertTrue(any(h["isDay"] for h in out["hours"]))


if __name__ == "__main__":
    unittest.main()


class Anchor(unittest.TestCase):
    def hours(self, pm):
        air, wx = responses(pm)
        return build_hours(air, wx, NOW)["hours"]

    def test_forecast_is_scaled_to_the_live_reading(self):
        from data_logic.forecast import anchor_hours
        hours, info = anchor_hours(self.hours([20] * 48), 40)
        self.assertEqual(info["factor"], 2.0)
        self.assertEqual(hours[0]["pm25"], 40)
        self.assertEqual(hours[0]["modelPm25"], 20)

    def test_scale_is_limited(self):
        from data_logic.forecast import anchor_hours
        _, info = anchor_hours(self.hours([20] * 48), 300)
        self.assertEqual(info["factor"], 2.0)
        _, info = anchor_hours(self.hours([20] * 48), 1)
        self.assertEqual(info["factor"], 0.5)

    def test_no_anchor_for_bad_or_tiny_values(self):
        from data_logic.forecast import anchor_hours
        h = self.hours([20] * 48)
        self.assertIsNone(anchor_hours(h, None)[1])
        self.assertIsNone(anchor_hours(h, -4)[1])
        self.assertIsNone(anchor_hours(h, True)[1])
        self.assertIsNone(anchor_hours(self.hours([2] * 48), 50)[1])

    def test_anchoring_can_change_the_verdict_but_not_the_best_hour(self):
        air, wx = responses([20 + (i % 5) for i in range(48)])
        raw = build_hours(air, wx, NOW)
        plain = forecast_view(0, 0, NOW, data=raw)
        scaled = forecast_view(0, 0, NOW, data=raw, anchor=40)
        a, b = plain["profiles"]["practice"]["windows"][0], scaled["profiles"]["practice"]["windows"][0]
        self.assertEqual(a["start"], b["start"])
        self.assertGreater(b["avgPm25"], a["avgPm25"])
        self.assertEqual(scaled["adjustment"]["stationNow"], 40)


class Smog(unittest.TestCase):
    def test_names_the_worst_spell(self):
        from data_logic.forecast import smog_note
        pm = [20] * 48
        for i in range(48):  # NOW is 18:00 local; make local 05:00-09:59 bad
            if 5 <= (18 + i) % 24 < 10:
                pm[i] = 70
        air, wx = responses(pm)
        note = smog_note(build_hours(air, wx, NOW)["hours"])
        self.assertEqual((note["worstStart"], note["worstEnd"]), (5, 10))
        self.assertIn("5 AM to 10 AM", note["text"])

    def test_flat_air_gets_no_warning_hours(self):
        from data_logic.forecast import smog_note
        air, wx = responses([30] * 48)
        note = smog_note(build_hours(air, wx, NOW)["hours"])
        self.assertIsNone(note["worstStart"])

    def test_too_little_data(self):
        from data_logic.forecast import smog_note
        self.assertIsNone(smog_note([]))
