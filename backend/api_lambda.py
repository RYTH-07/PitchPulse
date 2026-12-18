import json
import math
import os

from service import DEFAULT_RADIUS, MAX_RADIUS, MIN_RADIUS, find


def _reply(status, body):
    return {"statusCode": status, "headers": {"content-type": "application/json"}, "body": json.dumps(body)}


def handler(event, context):
    """GET ?lat=..&lon=..&radius=..[&refresh=1]. refresh=1 skips the cache and fetches live."""
    params = (event or {}).get("queryStringParameters") or {}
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
