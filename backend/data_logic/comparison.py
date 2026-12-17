"""Comparison Module: turns judge()/rank() results into the final recommendation."""

# Settings. Change a number here and the whole module follows.
STALE_AFTER_MIN = 60     # a reading older than this is flagged as stale
CLOSE_CALL_PERCENT = 10  # PM2.5 values within this % of each other are a "close call"
NEAR_KM = 2              # a station this close counts as "near the ground"
MID_KM = 5               # beyond NEAR_KM but within this counts as "moderately far"
FRESH_MIN = 30           # a reading this new counts as "very fresh"

# Lower number = more trustworthy. Used for sorting.
CONFIDENCE_ORDER = {"high": 0, "medium": 1, "low": 2, "none": 3}


def get_confidence(result):
    """Return "high", "medium", "low" or "none" for one ground's result."""
    if result["status"] != "ok":
        return "none"

    km = result["distanceKm"]
    age = result["ageMinutes"]

    if km <= NEAR_KM and age <= FRESH_MIN:
        return "high"
    if km <= MID_KM and age <= STALE_AFTER_MIN:
        return "medium"
    return "low"


def is_stale(result):
    """True if the reading is older than STALE_AFTER_MIN. No reading counts as not stale."""
    if result["status"] != "ok":
        return False
    return result["ageMinutes"] > STALE_AFTER_MIN


def explain(result, confidence):
    """Write one plain sentence about this ground's reading."""
    if result["status"] != "ok":
        return "No recent reading is available near this ground."

    station = result["reading"]["stationName"]
    km = result["distanceKm"]
    age = result["ageMinutes"]
    text = f"{station}, {km:.1f} km away, last reported {age} min ago."

    if confidence == "low":
        text += " Treat this number with caution."
    return text


def build_entry(result):
    """Turn one ground's result from rank()/judge() into one output entry."""
    confidence = get_confidence(result)
    reading = result["reading"] or {}

    return {
        "ground": result["ground"],
        "status": result["status"],
        "pm25": reading.get("pm25"),
        "stationName": reading.get("stationName"),
        "distanceKm": result["distanceKm"],
        "ageMinutes": result["ageMinutes"],
        "lastReported": reading.get("measuredAt"),
        "isStale": is_stale(result),
        "confidence": confidence,
        "explanation": explain(result, confidence),
    }


def compare(results):
    """Take the list from rank()/judge() and return the final recommendation."""
    entries = [build_entry(r) for r in results]

    # Best first: trustworthy readings before doubtful ones, then lowest PM2.5.
    entries = sorted(
        entries,
        key=lambda e: (CONFIDENCE_ORDER[e["confidence"]],
                       e["pm25"] if e["pm25"] is not None else 0),
    )

    for position, entry in enumerate(entries, start=1):
        entry["rank"] = position

    usable = [e for e in entries if e["status"] == "ok"]

    if not usable:
        return {
            "recommended": None,
            "overallStatus": "not_enough_data",
            "summary": "Not enough fresh data to recommend a ground right now.",
            "warnings": ["No ground has a recent reading nearby."],
            "grounds": entries,
        }

    warnings = []
    best = usable[0]
    overall = "ok"

    if best["confidence"] == "low":
        warnings.append(f"Even the best option, {best['ground']}, has a low-confidence reading.")

    # Close call: only when both readings are equally trustworthy.
    if len(usable) >= 2:
        second = usable[1]
        gap = abs(second["pm25"] - best["pm25"])
        same_tier = second["confidence"] == best["confidence"]
        if same_tier and best["pm25"] > 0 and gap / best["pm25"] * 100 <= CLOSE_CALL_PERCENT:
            overall = "close_call"
            warnings.append(
                f"{best['ground']} and {second['ground']} are too close to call "
                f"({best['pm25']} vs {second['pm25']} PM2.5)."
            )

    # "The hard part": a ground looks cleaner but its reading is less reliable.
    for e in usable[1:]:
        if e["pm25"] < best["pm25"] and e["confidence"] != best["confidence"]:
            warnings.append(
                f"{e['ground']} shows a lower PM2.5 ({e['pm25']} vs {best['pm25']}) "
                f"but its reading is less reliable, so {best['ground']} is ranked first."
            )

    for e in entries:
        if e["status"] != "ok":
            warnings.append(f"{e['ground']}: no recent reading nearby.")

    summary = f"{best['ground']} has the best air among the grounds with usable readings."
    return {
        "recommended": best["ground"],
        "overallStatus": overall,
        "summary": summary,
        "warnings": warnings,
        "grounds": entries,
    }