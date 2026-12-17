"""Teammate A: get the latest PM2.5 reading from each nearby station."""
import json
import urllib.request
from datetime import datetime, timedelta, timezone

BASE = "https://api.openaq.org/v3"


def _get(path, key):
    request = urllib.request.Request(BASE + path, headers={"X-API-Key": key})
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response)["results"]


def parse_time(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def fetch_readings(key, centre):
    cutoff = datetime.now(timezone.utc) - timedelta(days=2)
    readings = []
    for station in _get(f"/locations?coordinates={centre[0]},{centre[1]}&radius=25000&limit=100", key):
        last = (station.get("datetimeLast") or {}).get("utc")
        ids = {s["id"] for s in station["sensors"] if s["parameter"]["name"] == "pm25"}
        if not ids or not last or parse_time(last) < cutoff:
            continue
        try:
            for item in _get(f"/locations/{station['id']}/latest", key):
                if item["sensorsId"] in ids:
                    readings.append({
                        "stationId": station["id"], "stationName": station["name"],
                        "lat": station["coordinates"]["latitude"],
                        "lon": station["coordinates"]["longitude"],
                        "pm25": item["value"], "measuredAt": item["datetime"]["utc"],
                    })
        except OSError as error:  # one broken station must not stop the rest
            print(f"skipped station {station['id']}: {error}")
    return readings
