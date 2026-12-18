"""Teammate A: get the latest PM2.5 reading from each nearby station."""
import json
import math
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = "https://api.openaq.org/v3"


def _get(path, key):
    request = urllib.request.Request(BASE + path, headers={"X-API-Key": key})
    with urllib.request.urlopen(request, timeout=15) as response:
        data = json.load(response)
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise ValueError("unexpected response from OpenAQ")
    return data["results"]


def parse_time(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def _time_or_none(block):
    """Read block["utc"] as a time with a timezone, or None if missing or malformed."""
    try:
        time = parse_time(block["utc"])
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    return time if time.tzinfo else None


def _is_number(value, low, high):
    """True for a real number inside the range (rejects None, text, True, NaN)."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and low <= value <= high)


def _newest_reading(station, items, sensor_ids):
    """Return the station's newest valid PM2.5 reading, or None."""
    position = station.get("coordinates") or {}
    lat, lon = position.get("latitude"), position.get("longitude")
    if not (_is_number(lat, -90, 90) and _is_number(lon, -180, 180)):
        return None

    valid = []
    for item in items:
        if not isinstance(item, dict) or item.get("sensorsId") not in sensor_ids:
            continue
        time = _time_or_none(item.get("datetime"))
        if time and _is_number(item.get("value"), 0, 1000):
            valid.append((time, item))
    if not valid:
        return None

    _, item = max(valid, key=lambda pair: pair[0])
    return {
        "stationId": station["id"],
        "stationName": station.get("name") or "Unnamed station",
        "lat": lat, "lon": lon,
        "pm25": item["value"], "measuredAt": item["datetime"]["utc"],
    }


def _nearest(stations, grounds, per_ground=3, limit=20):
    """Only the stations that could matter to some ground, to save API calls."""
    from .rules import MAX_KM, distance_km
    picks = []
    for g in grounds:
        near = []
        for s in stations:
            p = s.get("coordinates") or {}
            try:
                km = distance_km(g["lat"], g["lon"], p["latitude"], p["longitude"])
            except (KeyError, TypeError):
                continue
            if km <= MAX_KM:
                near.append((km, s["id"], s))
        picks.append([s for _, _, s in sorted(near, key=lambda n: n[:2])[:per_ground]])
    chosen = {}
    for position in range(per_ground):  # every ground's closest station comes first
        for p in picks:
            if position < len(p):
                chosen.setdefault(p[position]["id"], p[position])
    return list(chosen.values())[:limit]


def fetch_readings(key, centre, grounds=None, radius_m=25000, cached=None, notes=None):
    cutoff = datetime.now(timezone.utc) - timedelta(days=1)

    def get(path):
        return cached("openaq:" + path, 600, lambda: _get(path, key)) if cached else _get(path, key)

    def usable(station):
        try:
            last = _time_or_none(station.get("datetimeLast"))
            ids = {s["id"] for s in station.get("sensors") or [] if s["parameter"]["name"] == "pm25"}
            return bool(ids and last and last >= cutoff)
        except (KeyError, TypeError, AttributeError):
            return False

    found = get(f"/locations?coordinates={centre[0]},{centre[1]}&radius={radius_m}&parameters_id=2&limit=1000")
    stations = [s for s in found if usable(s)]
    if grounds is not None:
        stations = _nearest(stations, grounds)
    readings = []
    for station in stations:
        try:  # one broken station must not stop the rest
            ids = {s["id"] for s in station["sensors"] if s["parameter"]["name"] == "pm25"}
            reading = _newest_reading(station, get(f"/locations/{station['id']}/latest"), ids)
            if reading:
                readings.append(reading)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            print(f"skipped station {station.get('id')}: {error}")
            limited = getattr(error, "code", None) == 429
            if notes is not None:
                note = ("OpenAQ's rate limit was reached, so some stations are missing. Try again in a minute."
                        if limited else "Some stations could not be read.")
                if note not in notes:
                    notes.append(note)
            if limited:
                break
    return readings
