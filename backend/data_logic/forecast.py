"""Forecast and best time to play, from the free Open-Meteo air-quality and weather APIs (no key needed).

The air-quality numbers are a regional computer model (CAMS), not station readings. They are good for
choosing WHEN the air will be cleaner today and tomorrow, but can sit above or below a live station reading.
"""
import json
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from .comparison import pm25_label
from .profiles import PROFILES, verdict_for_value

AIR = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER = "https://api.open-meteo.com/v1/forecast"
HOURS_AHEAD = 48
RAIN_LIMIT = 60          # a window with a chance of rain at or above this % is skipped
CLOSE_PERCENT = 10       # windows this close to the best are "about the same"; the earlier one is preferred
USER_AGENT = {"User-Agent": "PitchPulse/1.0 (cricket air-quality app)"}


def _get(base, params):
    url = f"{base}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=USER_AGENT), timeout=15) as response:
        data = json.load(response)
    if not isinstance(data, dict) or not isinstance(data.get("hourly"), dict):
        raise ValueError("unexpected response from Open-Meteo")
    return data


def _num(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and value == value else None


def fetch_forecast(lat, lon, now=None):
    """Hourly PM2.5, temperature, rain chance and daylight for the next two days, as plain dicts."""
    common = {"latitude": f"{lat:.4f}", "longitude": f"{lon:.4f}", "timeformat": "unixtime",
              "timezone": "auto", "forecast_days": 3}
    air = _get(AIR, {**common, "hourly": "pm2_5"})
    try:  # weather is a bonus: if it fails the air forecast still works
        weather = _get(WEATHER, {**common, "hourly": "temperature_2m,precipitation_probability,is_day"})
    except (OSError, ValueError) as error:
        print(f"weather forecast unavailable: {error}")
        weather = None
    return build_hours(air, weather, now)


def build_hours(air, weather, now=None):
    """Join the two responses by hour. Returns {"utcOffsetSeconds", "hours": [...]} from the current hour on."""
    now = now or datetime.now(timezone.utc)
    offset = int(air.get("utc_offset_seconds") or 0)
    times = air["hourly"].get("time") or []
    pm = air["hourly"].get("pm2_5") or []
    wx = {}
    if weather:
        w = weather["hourly"]
        for i, t in enumerate(w.get("time") or []):
            wx[t] = {"temp": _num(_at(w.get("temperature_2m"), i)),
                     "rain": _num(_at(w.get("precipitation_probability"), i)),
                     "day": _at(w.get("is_day"), i)}
    # The current hour is the latest series time not after now (in India, hours sit on :30 in UTC)
    stamps = [t for t in times if isinstance(t, int) and t <= now.timestamp()]
    start = max(stamps) if stamps else int(now.timestamp())
    local_today = (now + timedelta(seconds=offset)).date()
    hours = []
    for i, t in enumerate(times):
        value = _num(_at(pm, i))
        if value is None or not isinstance(t, int) or t < start or t >= start + HOURS_AHEAD * 3600:
            continue
        local = datetime.fromtimestamp(t + offset, timezone.utc)
        w = wx.get(t, {})
        day = w.get("day")
        hours.append({
            "t": t, "date": local.date().isoformat(), "hour": local.hour,
            "dayLabel": _day_label(local.date(), local_today),
            "pm25": round(value, 1), "category": pm25_label(value),
            "temp": w.get("temp"), "rain": w.get("rain"),
            # without weather data, treat 6:00 to 18:59 as daylight
            "isDay": bool(day) if day is not None else 6 <= local.hour < 19,
        })
    return {"utcOffsetSeconds": offset, "hours": hours, "hasWeather": bool(wx)}


def _at(seq, i):
    return seq[i] if isinstance(seq, list) and i < len(seq) else None


def _day_label(date, today):
    gap = (date - today).days
    return "Today" if gap == 0 else "Tomorrow" if gap == 1 else date.strftime("%a %d %b")


def _window_ok(window):
    consecutive = all(b["t"] - a["t"] == 3600 for a, b in zip(window, window[1:]))
    dry = all((h["rain"] or 0) < RAIN_LIMIT for h in window)
    return consecutive and dry and all(h["isDay"] for h in window)


def _summarise(window, profile):
    values = [h["pm25"] for h in window]
    avg, peak = round(sum(values) / len(values), 1), max(values)
    temps = [h["temp"] for h in window if h["temp"] is not None]
    rain = [h["rain"] for h in window if h["rain"] is not None]
    return {
        "start": window[0]["t"], "end": window[-1]["t"] + 3600, "hours": len(window),
        "dayLabel": window[0]["dayLabel"], "startHour": window[0]["hour"], "endHour": (window[-1]["hour"] + 1) % 24,
        "avgPm25": avg, "peakPm25": peak, "category": pm25_label(avg),
        "verdict": verdict_for_value(peak if peak > profile["avoidAbove"] else avg, profile),
        "tempC": round(sum(temps) / len(temps)) if temps else None,
        "rainChance": max(rain) if rain else None,
    }


def best_windows(hours, profile, limit=3):
    """Cleanest runs of daylight, dry hours for this profile's session length: [best, alt, alt]."""
    n = profile["hours"]
    candidates = []
    for i in range(len(hours) - n + 1):
        window = hours[i:i + n]
        if _window_ok(window):
            candidates.append((sum(h["pm25"] for h in window) / n, window[0]["t"], window))
    if not candidates:
        return []
    cleanest = min(c[0] for c in candidates)
    near = lambda c: c[0] <= cleanest * (1 + CLOSE_PERCENT / 100)
    # windows about as clean as the best count as equal, and the earliest of them goes first
    top = sorted(filter(near, candidates), key=lambda c: c[1]) + sorted(
        (c for c in candidates if not near(c)), key=lambda c: c[0])
    chosen, used = [], set()
    for _, _, window in top:
        stamps = {h["t"] for h in window}
        if stamps & used:
            continue
        chosen.append(_summarise(window, profile))
        used |= stamps
        if len(chosen) == limit:
            break
    return chosen


def advise(windows, hours, profile):
    """One sentence for the profile: when to play, or why not today."""
    if not windows:
        return {"headline": "No dry daylight window in the next two days.",
                "detail": "Rain or darkness covers every slot long enough for this activity."}
    best = windows[0]
    when = f"{best['dayLabel'].lower() if best['dayLabel'] != 'Today' else 'today'} {_clock(best['startHour'])} to {_clock(best['endHour'])}"
    now = hours[0] if hours else None
    if best["verdict"] == "avoid":
        return {"headline": f"No good time soon. The least bad is {when}.",
                "detail": f"Even then PM2.5 averages {best['avgPm25']}, above the {profile['avoidAbove']} limit for {profile['label'].lower()}."}
    if now and _window_ok(hours[:profile["hours"]]) and \
            sum(h["pm25"] for h in hours[:profile["hours"]]) / profile["hours"] <= best["avgPm25"] * (1 + CLOSE_PERCENT / 100):
        return {"headline": "Now is about as good as it gets.",
                "detail": f"Forecast PM2.5 averages {best['avgPm25']} over the next {profile['hours']} h; waiting will not help much."}
    return {"headline": f"Best time: {when}.",
            "detail": f"Forecast PM2.5 averages {best['avgPm25']} ({best['category']}) for those {best['hours']} h."}


def _clock(hour):
    return f"{hour % 12 or 12} {'AM' if hour % 24 < 12 else 'PM'}"


SMOG_SPREAD = 1.2    # the worst hours must be this much above the cleanest to be worth a warning
SMOG_BAND = 1.15     # hours this far above the daily average count as part of the smog spell


def smog_note(hours):
    """When in the day the air is usually worst, from the average of each clock hour across the forecast.

    Winter smog builds at night and in the early morning, so this tells the captain which hours to avoid
    even before looking at the best window. Returns None if there is too little data.
    """
    by_hour = {}
    for h in hours:
        by_hour.setdefault(h["hour"], []).append(h["pm25"])
    if len(by_hour) < 12:
        return None
    avg = {hr: sum(v) / len(v) for hr, v in by_hour.items()}
    mean, peak = sum(avg.values()) / len(avg), max(avg, key=avg.get)
    if avg[peak] < min(avg.values()) * SMOG_SPREAD:
        return {"worstStart": None, "worstEnd": None, "text": "The air stays fairly steady through the day."}
    limit = max(mean * SMOG_BAND, avg[peak] * 0.85)  # close to the peak, so the spell stays short and useful
    near = lambda hr: avg.get(hr % 24, 0) >= limit
    first = last = peak
    while near(first - 1) and (peak - first) < 7:
        first -= 1
    while near(last + 1) and (last - peak) < 7:
        last += 1
    start, end = first % 24, (last + 1) % 24
    return {"worstStart": start, "worstEnd": end,
            "text": f"Air is usually worst from {_clock(start)} to {_clock(end)}. Plan outside those hours."}


MIN_MODEL = 5      # below this the model is too small to scale reliably
FACTOR_RANGE = (0.5, 2.0)


def anchor_hours(hours, live):
    """Scale the model forecast so "now" matches the live station reading at the chosen ground.

    Winter smog is often under-forecast by regional models, so the model alone can say 20 while the station
    says 60. The shape of the day (when it gets better) comes from the model, the level from the station.
    The scale is limited to 0.5x to 2x so one odd reading cannot distort the whole forecast.
    """
    if not hours or not isinstance(live, (int, float)) or isinstance(live, bool) or not 0 <= live <= 1000:
        return hours, None
    model_now = hours[0]["pm25"]
    if model_now < MIN_MODEL:
        return hours, None
    factor = min(max(live / model_now, FACTOR_RANGE[0]), FACTOR_RANGE[1])
    adjusted = [{**h, "modelPm25": h["pm25"], "pm25": round(h["pm25"] * factor, 1),
                 "category": pm25_label(h["pm25"] * factor)} for h in hours]
    return adjusted, {"factor": round(factor, 2), "modelNow": model_now, "stationNow": live}


def forecast_view(lat, lon, now=None, fetch=fetch_forecast, anchor=None, data=None):
    """Everything the browser needs: hourly values, plus best windows and advice for every activity profile.

    `data` is the raw hourly forecast when the caller already has it (the API stores it for an hour);
    `anchor` is the live station PM2.5 at the ground, used to scale the forecast to that ground.
    """
    data = data or fetch(lat, lon, now)
    hours, adjustment = anchor_hours(data["hours"], anchor)
    profiles = {}
    for pid, profile in PROFILES.items():
        windows = best_windows(hours, profile)
        profiles[pid] = {"windows": windows, **advise(windows, hours, profile)}
    return {**data, "hours": hours, "profiles": profiles, "adjustment": adjustment, "smog": smog_note(hours),
            "model": "CAMS regional air-quality model via Open-Meteo",
            "lat": round(lat, 4), "lon": round(lon, 4)}
