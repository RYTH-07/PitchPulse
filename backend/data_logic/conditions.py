"""Weather and extra pollutants (PM10, ozone, NO2) for the search area, from the free Open-Meteo APIs (no key).

These are model estimates for the area, not station measurements. They add context to the PM2.5 readings
and never change which ground is ranked first.
"""
import json
import math
import urllib.parse
import urllib.request
from datetime import datetime, timezone

AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
CONDITIONS_TTL = 30 * 60  # seconds
TIMEOUT = 8  # seconds per request; the two requests run one after the other
USER_AGENT = {"User-Agent": "PitchPulse/1.0 (cricket air-quality app)"}

# field -> (name in the Open-Meteo reply, lowest accepted value, highest accepted value)
AIR_FIELDS = {"pm10": ("pm10", 0, 2000), "ozone": ("ozone", 0, 1000), "no2": ("nitrogen_dioxide", 0, 2000)}
WEATHER_FIELDS = {
    "temperatureC": ("temperature_2m", -60, 60),
    "humidity": ("relative_humidity_2m", 0, 100),
    "windKmh": ("wind_speed_10m", 0, 400),
    "precipMm": ("precipitation", 0, 500),
}


def _number(value, low, high):
    """The value as a float if it is a real number inside the range, else None (rejects None, text, True, NaN)."""
    ok = (isinstance(value, (int, float)) and not isinstance(value, bool)
          and math.isfinite(value) and low <= value <= high)
    return float(value) if ok else None


def _current(url, params):
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(f"{url}?{query}", headers=USER_AGENT)
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        body = json.load(response)
    current = body.get("current") if isinstance(body, dict) else None
    if not isinstance(current, dict):
        raise ValueError("unexpected response from Open-Meteo")
    return current


def _time_or_none(text):
    """Open-Meteo times look like 2026-12-19T13:15 and are UTC because no timezone is requested."""
    try:
        time = datetime.fromisoformat(str(text))
    except ValueError:
        return None
    return time if time.tzinfo else time.replace(tzinfo=timezone.utc)


def heat_index_c(temp_c, humidity):
    """US National Weather Service heat index in degrees C. Below about 27 C it is just the temperature."""
    f = temp_c * 9 / 5 + 32
    rh = humidity
    simple = 0.5 * (f + 61.0 + (f - 68.0) * 1.2 + rh * 0.094)
    if (simple + f) / 2 < 80:
        return round(temp_c, 1)
    hi = (-42.379 + 2.04901523 * f + 10.14333127 * rh - 0.22475541 * f * rh - 0.00683783 * f * f
          - 0.05481717 * rh * rh + 0.00122874 * f * f * rh + 0.00085282 * f * rh * rh
          - 0.00000199 * f * f * rh * rh)
    if rh < 13 and 80 <= f <= 112:
        hi -= ((13 - rh) / 4) * math.sqrt((17 - abs(f - 95)) / 17)
    elif rh > 85 and 80 <= f <= 87:
        hi += ((rh - 85) / 10) * ((87 - f) / 5)
    return round(max((hi - 32) * 5 / 9, temp_c), 1)


def _read(current, fields):
    return {name: _number(current.get(source), low, high) for name, (source, low, high) in fields.items()}


def _fetch(lat, lon):
    values, times, errors = {}, [], 0
    for url, fields, extra in (
        (AIR_URL, AIR_FIELDS, {}),
        (WEATHER_URL, WEATHER_FIELDS, {"wind_speed_unit": "kmh"}),
    ):
        params = {"latitude": f"{lat:.4f}", "longitude": f"{lon:.4f}",
                  "current": ",".join(source for source, _, _ in fields.values()), **extra}
        try:
            current = _current(url, params)
        except (OSError, ValueError) as error:  # one failing source must not hide the other
            print(f"open-meteo request failed: {error}")
            errors += 1
            values.update({name: None for name in fields})
            continue
        values.update(_read(current, fields))
        time = _time_or_none(current.get("time"))
        if time:
            times.append(time)
    if errors == 2:
        raise OSError("Open-Meteo is unavailable")
    t, rh = values["temperatureC"], values["humidity"]
    values["heatIndexC"] = heat_index_c(t, rh) if t is not None and rh is not None else None
    values["measuredAt"] = min(times).isoformat() if times else None
    values["source"] = "Open-Meteo (model estimate for the area)"
    return values


def fetch_conditions(lat, lon, cached=None, refresh=False):
    """Weather and extra pollutants near (lat, lon). `cached` (see cache.cached) keeps them for 30 minutes.

    Raises OSError or ValueError only when both Open-Meteo requests fail.
    """
    def fetch():
        return _fetch(lat, lon)
    if cached is None:
        return fetch()
    return cached(f"conditions:{lat:.2f},{lon:.2f}", CONDITIONS_TTL, fetch, refresh=refresh)
