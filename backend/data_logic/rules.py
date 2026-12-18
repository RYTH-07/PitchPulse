"""Teammate B: decide which reading to trust for each ground."""
from math import asin, cos, radians, sin, sqrt

from .openaq import parse_time

MAX_KM = 10
MAX_AGE_MIN = 180


def distance_km(lat1, lon1, lat2, lon2):  # Haversine formula
    a = (sin(radians(lat2 - lat1) / 2) ** 2
         + cos(radians(lat1)) * cos(radians(lat2)) * sin(radians(lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * asin(sqrt(a))


def judge(ground, readings, now):
    usable = []
    for r in readings:
        age = (now - parse_time(r["measuredAt"])).total_seconds() / 60
        km = distance_km(ground["lat"], ground["lon"], r["lat"], r["lon"])
        if 0 <= r["pm25"] <= 1000 and -10 <= age <= MAX_AGE_MIN and km <= MAX_KM:
            usable.append((km + max(age, 0) / 30, km, max(age, 0), r))  # 30 min old costs like 1 km
    if not usable:
        return {"ground": ground["name"], "status": "not_enough_data", "reading": None,
                "distanceKm": None, "ageMinutes": None,
                "reason": f"No reading within {MAX_KM} km from the last {MAX_AGE_MIN // 60} hours."}
    _, km, age, best = min(usable, key=lambda u: u[0])
    return {"ground": ground["name"], "status": "ok", "reading": best,
            "distanceKm": round(km, 1), "ageMinutes": round(age),
            "reason": f"{best['stationName']}, {km:.1f} km away, {age:.0f} min old."}


def rank(grounds, readings, now):
    results = [{**judge(g, readings, now), "fromYouKm": g.get("fromYouKm")} for g in grounds]
    return sorted(results, key=lambda x: (x["status"] != "ok", x["reading"]["pm25"] if x["reading"] else 0))
