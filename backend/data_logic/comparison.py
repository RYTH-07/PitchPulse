"""Comparison Module: turns judge()/rank() results into the final recommendation."""
from .profiles import DEFAULT_PROFILE, PROFILES, get_profile, verdict_for_value

# Settings. Change a number here and the whole module follows.
STALE_AFTER_MIN = 120    # a reading older than this is flagged as stale (PM2.5 moves slowly within 2 hours)
CLOSE_CALL_PERCENT = 10  # PM2.5 values within this % of each other are a "close call"
NEAR_KM = 3              # a station this close counts as "near the ground"
MID_KM = 6               # beyond NEAR_KM but within this counts as "moderately far"
FRESH_MIN = 120          # inside the stale window a reading counts as fresh: distance decides confidence
CLEANER_BY_PERCENT = 10  # a less reliable ground is worth mentioning when it is at least this % cleaner
ON_SITE_KM = 0.2         # a station this close is treated as being at the ground
RECHECK_MIN = 60         # when readings are unreliable, suggest checking again after this long

# Lower number = more trustworthy. High and medium share a tier, so they compete on PM2.5 alone;
# low-confidence readings can never outrank a reliable one (picking the lowest of noisy numbers favours errors).
CONFIDENCE_ORDER = {"high": 0, "medium": 0, "low": 1, "none": 2}

# (upper limit in PM2.5, label). First band the value fits into wins.
# Approximation of common PM2.5 categories; confirm with the team.
PM25_BANDS = [
    (12, "good"),
    (35, "moderate"),
    (55, "unhealthy for sensitive groups"),
    (150, "unhealthy"),
    (250, "very unhealthy"),
]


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


def confidence_reason(result, confidence):
    """Say which of distance and age set the confidence level."""
    if confidence == "none":
        return "No station within range has a recent PM2.5 reading."
    km, age = result["distanceKm"], result["ageMinutes"]
    far = "close" if km <= NEAR_KM else "moderately far" if km <= MID_KM else "distant"
    old = "very fresh" if age <= FRESH_MIN else "recent" if age <= STALE_AFTER_MIN else "old"
    return f"{confidence.title()}: the station is {far} ({km} km) and the reading is {old} ({age} min)."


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
        "confidenceReason": confidence_reason(result, confidence),
        "category": pm25_label(reading["pm25"]) if reading else None,
        "stationId": reading.get("stationId"),
        "stationLat": reading.get("lat"),
        "stationLon": reading.get("lon"),
        "onSite": bool(reading) and result["distanceKm"] <= ON_SITE_KM,
        "fromYouKm": result.get("fromYouKm"),
        "explanation": explain(result, confidence),
    }


def pm25_label(pm25):
    """Turn a PM2.5 number into a plain word such as "moderate"."""
    for upper_limit, label in PM25_BANDS:
        if pm25 <= upper_limit:
            return label
    return "hazardous"


def make_advice(best, profile=None):
    """Practice advice for the recommended ground. best is one entry from build_entry()."""
    if best is None:
        return "No reliable reading is available, so no recommendation can be made."

    profile = profile or get_profile(DEFAULT_PROFILE)
    label = pm25_label(best["pm25"])
    if best["isStale"] or best["confidence"] == "low":
        return (f"{best['ground']} showed {label} air ({best['pm25']} PM2.5), "
                f"but the reading is not fully reliable. "
                f"Check again in {RECHECK_MIN} minutes before deciding.")
    text = (f"Current air at {best['ground']} is estimated as {label} ({best['pm25']} PM2.5), "
            f"based on a recent nearby station, not a measurement on the pitch.")
    verdict = verdict_for(best, profile)
    if verdict == "avoid":
        text += (f" That is above the {profile['avoidAbove']} limit for {profile['label'].lower()}: "
                 "consider a shorter, lighter session or postponing.")
    elif verdict == "caution":
        text += (f" That is above the {profile['goMax']} comfort level for {profile['label'].lower()}, "
                 "so keep the session shorter and watch for coughing or tiredness.")
    return text


def verdict_for(best, profile=None):
    """go / caution / avoid / unknown, from the recommended entry and an activity profile."""
    if best is None:
        return "unknown"
    return verdict_for_value(best["pm25"], profile or get_profile(DEFAULT_PROFILE), stale=best["isStale"])


def profile_views(entries, best, reliable):
    """Verdict, summary and advice for every activity profile, so the browser can switch without a new request."""
    views = {}
    for pid, profile in PROFILES.items():
        verdict = verdict_for(best, profile) if (best and reliable) else "unknown"
        if best is None:
            summary = "Not enough fresh data to recommend a ground right now."
        elif not reliable:
            summary = "No recommendation: every available reading is distant or old."
        elif verdict == "avoid":
            summary = (f"Not a good time for {profile['label'].lower()}: even the most reliable reading, "
                       f"at {best['ground']}, is {pm25_label(best['pm25'])}.")
        else:
            summary = f"{best['ground']} is the best-supported choice for {profile['label'].lower()}."
        views[pid] = {"id": pid, "label": profile["label"], "goMax": profile["goMax"],
                      "avoidAbove": profile["avoidAbove"], "verdict": verdict, "summary": summary,
                      "advice": make_advice(best, profile)}
    for e in entries:  # how each ground suits each activity
        e["fit"] = {pid: (verdict_for(e, p) if e["status"] == "ok" else "unknown") for pid, p in PROFILES.items()}
    return views


def compare(results):
    """Take the list from rank()/judge() and return the final recommendation."""
    entries = [build_entry(r) for r in results]

    # Best first: trustworthy readings before doubtful ones, then lowest PM2.5.
    entries = sorted(
        entries,
        key=lambda e: (CONFIDENCE_ORDER[e["confidence"]],
                       e["pm25"] if e["pm25"] is not None else 0,
                       e["fromYouKm"] or 0),
    )

    for position, entry in enumerate(entries, start=1):
        entry["rank"] = position

    usable = [e for e in entries if e["status"] == "ok"]
    missing = [e["ground"] for e in entries if e["status"] != "ok"]
    warnings = []
    if missing:
        more = f" and {len(missing) - 3} more" if len(missing) > 3 else ""
        warnings.append(f"No recent reading nearby for: {', '.join(missing[:3])}{more}.")
    for e in entries:
        e["why"] = "No usable reading, so it cannot be compared."

    if not usable:
        return {
            "profiles": profile_views(entries, None, False),
            "defaultProfile": DEFAULT_PROFILE,
            "recommended": None,
            "verdict": "unknown",
            "cleanerButLessCertain": None,
            "staleAfterMin": STALE_AFTER_MIN,
            "scale": "US EPA PM2.5 categories",
            "overallStatus": "not_enough_data",
            "summary": "Not enough fresh data to recommend a ground right now.",
            "advice": make_advice(None),
            "warnings": warnings or ["No ground has a recent reading nearby."],
            "grounds": entries,
        }

    best = usable[0]
    overall = "ok"
    shares = lambda a, b: a["stationId"] is not None and a["stationId"] == b["stationId"]
    tier = lambda e: CONFIDENCE_ORDER[e["confidence"]]
    best["why"] = "Ranked first: the lowest PM2.5 among the readings we can rely on."
    for e in usable[1:]:
        if shares(e, best):
            e["why"] = f"Uses the same station as {best['ground']}, so air data cannot separate them."
        elif tier(e) != tier(best):
            e["why"] = f"Ranked below {best['ground']} because its reading is less reliable."
        elif e["pm25"] == best["pm25"]:
            e["why"] = f"Same PM2.5 as {best['ground']}, but farther from your location."
        else:
            e["why"] = f"{round(e['pm25'] - best['pm25'], 1)} µg/m³ higher than {best['ground']}."

    if len(usable) >= 2:
        second = usable[1]
        gap = abs(second["pm25"] - best["pm25"])
        same_tier = tier(second) == tier(best)
        if same_tier and gap <= best["pm25"] * CLOSE_CALL_PERCENT / 100:
            overall = "close_call"
            if shares(best, second):
                warnings.append(f"{best['ground']} and {second['ground']} share one station, so they are "
                                "too close to call. The one nearer to you is listed first.")
            else:
                warnings.append(f"{best['ground']} and {second['ground']} are too close to call "
                                f"({best['pm25']} vs {second['pm25']} PM2.5).")

    # "The hard part": a ground looks cleaner but its reading is less reliable.
    cleaner = [e for e in usable[1:] if tier(e) != tier(best) and e["pm25"] <= best["pm25"] * (100 - CLEANER_BY_PERCENT) / 100]
    cleaner_name = None
    if cleaner:
        e = min(cleaner, key=lambda x: x["pm25"])
        cleaner_name = e["ground"]
        warnings.append(f"{e['ground']} shows a lower PM2.5 ({e['pm25']} vs {best['pm25']}) "
                        f"but its reading is less reliable, so {best['ground']} is ranked first.")

    reliable = best["confidence"] != "low"
    if reliable:
        summary = f"{best['ground']} is the best-supported choice for practice."
        if verdict_for(best) == "avoid":
            summary = (f"Not a good time to practise: even the most reliable reading, at {best['ground']}, "
                       f"is {pm25_label(best['pm25'])}.")
    else:
        overall = "not_enough_data"
        summary = "No recommendation: every available reading is distant or old."
        best["why"] = "Listed first, but its low-confidence reading is too weak to recommend it."
        warnings.append(f"Even the best option, {best['ground']}, has a low-confidence reading.")
    return {
        "profiles": profile_views(entries, best, reliable),
        "defaultProfile": DEFAULT_PROFILE,
        "recommended": best["ground"] if reliable else None,
        "verdict": verdict_for(best) if reliable else "unknown",
        "cleanerButLessCertain": cleaner_name if reliable else None,
        "staleAfterMin": STALE_AFTER_MIN,
        "scale": "US EPA PM2.5 categories",
        "overallStatus": overall,
        "summary": summary,
        "advice": make_advice(best),
        "warnings": warnings,
        "grounds": entries,
    }
