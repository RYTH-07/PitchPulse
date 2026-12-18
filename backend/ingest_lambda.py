"""EventBridge: refresh areas searched in the last 3 hours, so a fallback copy exists."""
import os
import time

import service
from data_logic import cache


def handler(event, context):
    areas = [a for a in (cache.get("recent")[0] or []) if time.time() - a[3] < 3 * 3600]
    done = 0
    for lat, lon, radius, _ in areas:
        try:
            service.find(lat, lon, radius, os.environ["OPENAQ_API_KEY"])
            done += 1
        except (OSError, ValueError) as error:
            print(f"refresh failed: {error}")
    return {"refreshed": done}
