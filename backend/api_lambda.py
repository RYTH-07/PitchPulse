import json
import math
import os
import time

import service
from data_logic import cache, places


def _number(params, name, low, high, default=None):
    try:
        value = float(params.get(name, default))
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a number") from None
    if not (math.isfinite(value) and low <= value <= high):
        raise ValueError(f"{name} must be between {low} and {high}")
    return value


def _reply(status, body):
    return {"statusCode": status, "headers": {"content-type": "application/json"}, "body": json.dumps(body)}


def handler(event, context):
    params = event.get("queryStringParameters") or {}
    try:
        if "q" in params:
            text = params["q"].strip().lower()
            if not 2 <= len(text) <= 100:
                return _reply(400, {"error": "Enter 2 to 100 characters."})
            return _reply(200, {"places": cache.cached(f"search:{text}", 604800, lambda: places.search(text))})
        try:
            lat = round(_number(params, "lat", -90, 90), 3)
            lon = round(_number(params, "lon", -180, 180), 3)
            radius = _number(params, "radius", service.MIN_RADIUS, service.MAX_RADIUS, service.DEFAULT_RADIUS)
        except ValueError as error:
            return _reply(400, {"error": str(error)})
        body = service.find(lat, lon, radius, os.environ["OPENAQ_API_KEY"])
        remember(lat, lon, radius)
        return _reply(200, body)
    except (OSError, ValueError) as error:
        print(f"upstream failure: {error}")
        return _reply(502, {"error": "The map service is busy or unreachable. Try again in a minute."})


def remember(lat, lon, radius):
    """Keep the last few searched areas for the scheduled refresh."""
    areas = [a for a in (cache.get("recent")[0] or []) if a[:3] != [lat, lon, radius]]
    cache.put("recent", [[lat, lon, radius, int(time.time())]] + areas[:2])
