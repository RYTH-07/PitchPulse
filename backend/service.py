"""One request: discover grounds, fetch nearby readings, compare."""
from datetime import datetime, timezone

from data_logic import cache, explain, places, scoring
from data_logic.comparison import compare
from data_logic.conditions import fetch_conditions
from data_logic.openaq import fetch_readings
from data_logic.rules import MAX_KM, rank

MIN_RADIUS, MAX_RADIUS, DEFAULT_RADIUS = 1, 15, 5  # km; OpenAQ allows 25 km = 15 + MAX_KM


def find(lat, lon, radius, key, refresh=False):
    """refresh=True skips the stored copies and asks Amazon Location and OpenAQ live (results are stored again)."""
    spot = f"{lat:.3f},{lon:.3f}"
    notes, readings, source = [], [], "aws"
    try:
        grounds = cache.cached(f"grounds:{spot}:{radius:g}", 86400, lambda: places.discover(lat, lon, radius),
                               refresh=refresh)
    except (OSError, ValueError) as error:
        print(f"ground search failed, trying Nominatim: {error}")
        grounds = places.fallback(lat, lon, radius)  # not cached, so a recovered search is used next time
        source = "openstreetmap"
        notes.append("Amazon Location search is unavailable, so this list comes from OpenStreetMap and may be incomplete.")
    try:
        place = cache.cached(f"place:{spot}", 604800, lambda: places.name_of(lat, lon))
    except (OSError, ValueError):
        place = ""
    if grounds:
        try:
            readings = fetch_readings(key, (round(lat, 4), round(lon, 4)),
                                      radius_m=int(min(25, radius + MAX_KM) * 1000), cached=cache.cached,
                                      refresh=refresh)
        except (OSError, ValueError) as error:
            print(f"OpenAQ unavailable: {error}")
            notes.append("Air-quality data is unavailable right now. Try again in a few minutes.")
    conditions = None
    if grounds:
        try:  # extra context only: a failure here never affects the PM2.5 answer
            conditions = fetch_conditions(lat, lon, cached=cache.cached, refresh=refresh)
        except (OSError, ValueError) as error:
            print(f"weather unavailable: {error}")
    now = datetime.now(timezone.utc)
    result = compare(rank(grounds, readings, now))
    scoring.attach(result, conditions)
    explain.attach(result, conditions)
    extras = {g["name"]: g for g in grounds}
    for entry in result["grounds"]:
        g = extras[entry["ground"]]
        entry.update({k: g[k] for k in ("id", "lat", "lon", "locality", "details", "cricket", "private", "fromYouKm") if k in g})
    result["warnings"] = notes + (result["warnings"] if grounds else [])
    return {**result, "generatedAt": now.isoformat(), "place": place, "radiusKm": radius, "refreshed": refresh,
            "source": source}
