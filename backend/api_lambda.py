import json
import os

from data_logic import cache, places
from service import DEFAULT_RADIUS, MAX_RADIUS, MIN_RADIUS, find


def _reply(status, body):
    return {"statusCode": status, "headers": {"content-type": "application/json"}, "body": json.dumps(body)}


def handler(event, context):
    """GET ?q=.. for place lookup, or ?lat=..&lon=..&radius=..[&refresh=1] for grounds."""
    params = (event or {}).get("queryStringParameters") or {}

    q = (params.get("q") or "").strip()
    if q:
        if len(q) < 2:
            return _reply(400, {"error": "Query must be at least 2 characters."})
        try:
            matches = cache.cached(f"search:{q.lower()}", 604800, lambda: places.search(q))
            return _reply(200, {"places": matches})
        except Exception as error:
            print(f"place search failed: {error}")
            return _reply(502, {"error": "Could not search places right now. Try again shortly."})

    try:
        lat, lon = float(params["lat"]), float(params["lon"])
        radius = float(params.get("radius") or DEFAULT_RADIUS)
    except (KeyError, TypeError, ValueError):
        return _reply(400, {"error": "lat and lon are required numbers."})
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return _reply(400, {"error": "lat or lon is out of range."})
    radius = min(max(radius, MIN_RADIUS), MAX_RADIUS)
    refresh = str(params.get("refresh", "")).lower() in ("1", "true", "yes")
    try:
        return _reply(200, find(lat, lon, radius, os.environ["OPENAQ_API_KEY"], refresh=refresh))
    except Exception as error:
        print(f"request failed: {error}")
        return _reply(502, {"error": "Grounds or air-quality data could not be fetched. Try again shortly."})
