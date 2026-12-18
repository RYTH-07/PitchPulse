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


READINGS_TTL = 30 * 60  # seconds


def fetch_readings(key, centre, radius_m=25000, cached=None, refresh=False):
    """Newest PM2.5 reading per station near centre. `cached` (see cache.cached) keeps the list for 30 minutes."""
    def fetch():
        return _fetch_readings(key, centre, radius_m)
    if cached is None:
        return fetch()
    return cached(f"readings:{centre[0]:.3f},{centre[1]:.3f}:{radius_m}", READINGS_TTL, fetch, refresh=refresh)


def _fetch_readings(key, centre, radius_m, notes=None):
    cutoff = datetime.now(timezone.utc) - timedelta(days=2)
    readings = []
    stations = _get(f"/locations?coordinates={centre[0]},{centre[1]}&radius={radius_m}&limit=100", key)
    for station in stations:
        try:  # one broken station must not stop the rest
            if "datetimeLast" in station:
                last_seen = _time_or_none(station.get("datetimeLast"))
                if not last_seen or last_seen < cutoff:
                    continue
            ids = {s["id"] for s in station["sensors"] if s["parameter"]["name"] == "pm25"}
            reading = _newest_reading(station, _get(f"/locations/{station['id']}/latest", key), ids)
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
