import json
import os
from datetime import datetime, timezone

from data_logic import cache, forecast, places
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
        if str(params.get("forecast", "")).lower() in ("1", "true", "yes"):
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                return _reply(400, {"error": "lat or lon is out of range."})
            try:  # the raw hourly forecast is stored per ~1 km cell for the current hour; profiles and anchoring are cheap
                key = f"forecast:{lat:.2f},{lon:.2f}:{datetime.now(timezone.utc):%Y%m%d%H}"
                raw = cache.cached(key, 3600, lambda: forecast.fetch_forecast(lat, lon))
                try:
                    anchor = float(params["anchor"])  # live PM2.5 at the ground, optional
                except (KeyError, TypeError, ValueError):
                    anchor = None
                return _reply(200, forecast.forecast_view(lat, lon, anchor=anchor, data=raw))
            except Exception as error:
                print(f"forecast failed: {error}")
                return _reply(502, {"error": "The forecast is unavailable right now. Try again shortly."})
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
