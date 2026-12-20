"""Play score: one 0-100 number per ground from air, heat, wind and rain, with every factor shown.

The score is extra information. It never changes the ranking or the go / caution / avoid verdict,
which still come from comparison.py. Breakpoints are approximations of common health and comfort
guidance (US EPA categories for the pollutants, NWS heat categories); confirm with the team.
"""

# (value, points) pairs; points between two values are interpolated. Outside the list the end points apply.
CURVES = {
    "pm25": [(0, 100), (12, 85), (35, 60), (55, 40), (150, 10), (250, 0)],
    "pm10": [(0, 100), (54, 80), (154, 55), (254, 35), (354, 15), (604, 0)],
    "ozone": [(0, 100), (100, 85), (137, 65), (167, 40), (206, 15), (400, 0)],         # ug/m3, about 1.96 per ppb
    "no2": [(0, 100), (100, 85), (188, 60), (677, 25), (1250, 0)],                      # ug/m3, about 1.88 per ppb
    "heat": [(0, 70), (10, 95), (15, 100), (27, 100), (32, 70), (41, 35), (54, 5), (60, 0)],  # heat index, C
    "wind": [(0, 100), (20, 100), (40, 60), (60, 20), (90, 0)],                          # km/h
    "rain": [(0, 100), (0.2, 85), (1, 50), (4, 15), (10, 0)],                            # mm in the last hour
}

# key, label, unit, weight, curve, where the value comes from
FACTORS = [
    ("pm25", "PM2.5", "µg/m³", 0.40, "pm25"),
    ("heat", "Heat", "°C", 0.15, "heat"),
    ("pm10", "PM10", "µg/m³", 0.10, "pm10"),
    ("ozone", "Ozone", "µg/m³", 0.10, "ozone"),
    ("no2", "NO₂", "µg/m³", 0.10, "no2"),
    ("rain", "Rain", "mm", 0.10, "rain"),
    ("wind", "Wind", "km/h", 0.05, "wind"),
]
CONDITION_KEY = {"heat": "heatIndexC", "pm10": "pm10", "ozone": "ozone", "no2": "no2", "rain": "precipMm", "wind": "windKmh"}

BAD_BELOW = 25     # a factor under this points is "bad" and caps the whole score
CAP_SCORE = 40     # one bad factor cannot be averaged away
GOOD_FROM, FAIR_FROM = 75, 50
LIMIT_BELOW = 55   # the weakest factor is named as the limit when it is under this


def points(curve, value):
    """Points (0-100) for a value, by straight lines between the curve's breakpoints."""
    pairs = CURVES[curve]
    if value <= pairs[0][0]:
        return pairs[0][1]
    for (x1, y1), (x2, y2) in zip(pairs, pairs[1:]):
        if value <= x2:
            return y1 + (y2 - y1) * (value - x1) / (x2 - x1)
    return pairs[-1][1]


def status_of(pts):
    return "good" if pts >= 80 else "fair" if pts >= 55 else "poor" if pts >= BAD_BELOW else "bad"


def label_of(score):
    return "Good" if score >= GOOD_FROM else "Fair" if score >= FAIR_FROM else "Poor" if score >= BAD_BELOW else "Very poor"


def play_score(pm25, conditions):
    """Score one ground. `conditions` is the dict from conditions.fetch_conditions, or None.

    Factors with no data are left out and the remaining weights are scaled up, so the answer says
    which factors it used. Returns None when there is no PM2.5 to score.
    """
    if pm25 is None:
        return None
    conditions = conditions or {}
    used, missing = [], []
    for key, label, unit, weight, curve in FACTORS:
        value = pm25 if key == "pm25" else conditions.get(CONDITION_KEY[key])
        if value is None:
            missing.append(label)
            continue
        pts = points(curve, value)
        used.append({"key": key, "label": label, "value": round(value, 1), "unit": unit,
                     "points": round(pts), "status": status_of(pts), "weight": weight})
    total = sum(f["weight"] for f in used)
    score = sum(f["points"] * f["weight"] for f in used) / total
    worst = min(used, key=lambda f: f["points"])
    if worst["points"] < BAD_BELOW:
        score = min(score, CAP_SCORE)
    for f in used:
        f["weight"] = round(f["weight"] / total, 2)
    return {
        "value": round(score),
        "label": label_of(score),
        "limitedBy": worst["label"] if worst["points"] < LIMIT_BELOW else None,
        "factors": used,
        "missing": missing,
    }


def attach(result, conditions):
    """Add `playScore` to every ground in a compare() result, and `conditions` to the result itself."""
    for entry in result["grounds"]:
        entry["playScore"] = play_score(entry["pm25"], conditions)
    result["conditions"] = {"available": True, **conditions} if conditions else {"available": False}
    return result
