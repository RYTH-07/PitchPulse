"""Activity profiles: the same air is fine for a stroll and not fine for a long match or a junior session.

A profile changes only how the PM2.5 number is judged (go / caution / avoid) and how long a
"best time" window needs to be. It never changes which ground ranks first.
Thresholds are in µg/m³. They are practical guidance built on the US EPA bands, not medical advice.
"""

DEFAULT_PROFILE = "practice"

# go_max: at or below this is a "go". avoid_above: above this is "avoid". In between is "caution".
# hours: how long the session usually lasts, used to find the best window in the forecast.
PROFILES = {
    "casual": {
        "label": "Casual play", "goMax": 35, "avoidAbove": 75, "hours": 2,
        "note": "Light, social cricket. The most relaxed limits.",
    },
    "practice": {
        "label": "Practice & nets", "goMax": 35, "avoidAbove": 55, "hours": 2,
        "note": "Regular training. Matches the original PitchPulse limits.",
    },
    "match": {
        "label": "Match play", "goMax": 25, "avoidAbove": 45, "hours": 3,
        "note": "Hours of mixed effort, so a stricter limit.",
    },
    "fitness": {
        "label": "Fitness & drills", "goMax": 12, "avoidAbove": 35, "hours": 1,
        "note": "Hard running and fielding drills. You breathe much more air.",
    },
    "sensitive": {
        "label": "Juniors & sensitive", "goMax": 12, "avoidAbove": 25, "hours": 2,
        "note": "Children, older players, or anyone with asthma or heart conditions.",
    },
}


def get_profile(profile_id):
    """The profile for an id. Unknown or missing ids fall back to the default."""
    return PROFILES.get(profile_id) or PROFILES[DEFAULT_PROFILE]


def profile_id(value):
    return value if value in PROFILES else DEFAULT_PROFILE


def verdict_for_value(pm25, profile, stale=False):
    """go / caution / avoid for one PM2.5 value under one profile. A stale reading can never be a plain go."""
    if pm25 is None:
        return "unknown"
    if pm25 > profile["avoidAbove"]:
        return "avoid"
    if pm25 > profile["goMax"] or stale:
        return "caution"
    return "go"


def public_profiles():
    """Profile list for the API: id plus the numbers the browser needs to colour the forecast."""
    return {pid: {"id": pid, **p} for pid, p in PROFILES.items()}
