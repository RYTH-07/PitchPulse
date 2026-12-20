"""Explanations: why this ground won, why the others lost, how fresh each reading is, and which rule set the verdict.

Everything here only describes decisions that comparison.py and profiles.py already made. The numbers come from
their own settings, so changing a threshold there changes the explanation too.
"""
from .comparison import CLOSE_CALL_PERCENT, FRESH_MIN, MID_KM, NEAR_KM, STALE_AFTER_MIN, pm25_label
from .profiles import PROFILES

PASS, WARN, FAIL, INFO = "pass", "warn", "fail", "info"


def _check(name, value, rule, status):
    return {"name": name, "value": value, "rule": rule, "status": status}


def checks_for(entry):
    """The three tests that set a ground's confidence, in plain terms. Empty when there is no reading."""
    if entry["status"] != "ok":
        return []
    km, age = entry["distanceKm"], entry["ageMinutes"]
    distance = PASS if km <= NEAR_KM else WARN if km <= MID_KM else FAIL
    freshness = PASS if age <= FRESH_MIN else FAIL
    return [
        _check("Station distance", f"{km} km", f"near is up to {NEAR_KM} km, usable up to {MID_KM} km", distance),
        _check("Reading age", f"{age} min", f"fresh up to {FRESH_MIN} min, stale after {STALE_AFTER_MIN} min", freshness),
        _check("Confidence", entry["confidence"], "high or medium can win; low never outranks them",
               PASS if entry["confidence"] in ("high", "medium") else WARN),
    ]


def freshness_for(entry):
    """How old the reading is against the stale limit, for the freshness table."""
    if entry["status"] != "ok":
        return None
    age = entry["ageMinutes"]
    return {"ground": entry["ground"], "ageMinutes": age, "limitMin": STALE_AFTER_MIN,
            "stale": age > STALE_AFTER_MIN, "usedPercent": min(100, round(100 * age / STALE_AFTER_MIN))}


def verdict_rules():
    """The go / caution / avoid rule for every activity profile, from the limits in profiles.py."""
    return {pid: (f"Go: PM2.5 up to {p['goMax']} and the reading is not stale. "
                  f"Caution: above {p['goMax']} up to {p['avoidAbove']}, or the reading is stale. "
                  f"Avoid: above {p['avoidAbove']}.")
            for pid, p in PROFILES.items()}


def explain_result(result, conditions=None):
    """One explanation block for the whole answer."""
    entries = result["grounds"]
    usable = [e for e in entries if e["status"] == "ok"]
    best = next((e for e in entries if e["ground"] == result["recommended"]), None)
    steps = [{"title": "Readings checked",
              "detail": f"{len(usable)} of {len(entries)} grounds have a station reading close and recent enough to use.",
              "status": INFO}]
    if best:
        steps.append({"title": "How they are ordered",
                      "detail": ("Reliable readings (high or medium confidence) are compared on PM2.5 first. "
                                 "A low-confidence reading can look cleaner but never outranks a reliable one."),
                      "status": INFO})
        steps.append({"title": "Winner",
                      "detail": f"{best['ground']} has the lowest PM2.5 ({best['pm25']} µg/m³, "
                                f"{pm25_label(best['pm25'])}) among the reliable readings.",
                      "status": PASS})
    if result["overallStatus"] == "close_call":
        steps.append({"title": "Close call",
                      "detail": f"The top two are within {CLOSE_CALL_PERCENT}% of each other, so treat them as a tie.",
                      "status": WARN})
    if best and best.get("playScore"):
        score = best["playScore"]
        limited = f" Held back mainly by {score['limitedBy']}." if score["limitedBy"] else ""
        steps.append({"title": "Play score",
                      "detail": f"{score['value']}/100 ({score['label']}) from air, heat, wind and rain.{limited} "
                                "It is extra information and does not change the ranking.",
                      "status": INFO})
    lost = [{"ground": e["ground"], "reason": e["why"], "pm25": e["pm25"], "confidence": e["confidence"],
             "gapFromBest": round(e["pm25"] - best["pm25"], 1) if best and e["pm25"] is not None else None}
            for e in entries if best and e["ground"] != best["ground"]]
    quality = ["PM2.5 comes from the nearest air-quality station, not from a sensor on the pitch."]
    if conditions:
        quality.append("Weather, PM10, ozone and NO₂ are model estimates for the area (Open-Meteo), not station readings.")
    else:
        quality.append("Weather and extra pollutant data could not be loaded, so the play score uses PM2.5 only.")
    return {"headline": result["summary"], "steps": steps, "lost": lost,
            "freshness": [f for f in map(freshness_for, entries) if f], "verdictRules": verdict_rules(),
            "dataQuality": quality}


def attach(result, conditions=None):
    """Add `checks` to every ground and `explain` to the result. Call after scoring.attach."""
    for entry in result["grounds"]:
        entry["checks"] = checks_for(entry)
    result["explain"] = explain_result(result, conditions)
    return result
