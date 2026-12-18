"""OpenStreetMap: find grounds (Overpass) and name places (Nominatim)."""
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from .rules import distance_km

AGENT = {"User-Agent": "ClearAirWindow/1.0 (campus cricket air-quality app)"}
OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://overpass.private.coffee/api/interpreter"]
NOMINATIM = "https://nominatim.openstreetmap.org"
MAX_GROUNDS = 25


class UpstreamError(OSError):
    """The service answered, but not with usable JSON."""


def _snippet(raw):
    return " ".join(raw.decode("utf-8", "replace").split())[:200]


def _json(url, data=None):
    """Fetch JSON. Every failure says which URL, which status and what the body looked like."""
    request = urllib.request.Request(url, data=data, headers=AGENT)
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            status, kind, raw = response.status, response.headers.get("content-type", ""), response.read()
    except urllib.error.HTTPError as error:
        try:
            body = _snippet(error.read())
        except OSError:
            body = ""
        raise UpstreamError(f"{url} HTTP {error.code}: {body}") from None
    print(f"{url} -> {status} {kind} {len(raw)} bytes")
    if not raw.strip():
        raise UpstreamError(f"{url} HTTP {status}: empty body")
    try:
        return json.loads(raw)
    except ValueError:
        raise UpstreamError(f"{url} HTTP {status} {kind}: not JSON: {_snippet(raw)}") from None


def discover(lat, lon, radius_km):
    area = f"(around:{int(radius_km * 1000)},{lat},{lon})"
    query = ('[out:json][timeout:18];('
             f'nwr["sport"~"cricket"]["leisure"]{area};'
             f'nwr["leisure"~"^(stadium|sports_centre|pitch)$"]["name"][!"sport"]{area};'
             f'nwr["leisure"~"^(stadium|pitch)$"]["name"]["sport"="multi"]{area};'
             f'nwr["landuse"="recreation_ground"]["name"]{area};'
             ');out center tags;')
    body = urllib.parse.urlencode({"data": query}).encode()
    errors, started = [], time.monotonic()
    for url in OVERPASS:
        if time.monotonic() - started > 35:  # leave room inside the Lambda timeout
            break
        try:
            data = _json(url, body)
            if not isinstance(data, dict) or not isinstance(data.get("elements"), list):
                raise UpstreamError(f"{url}: reply has no 'elements' list")
            # Overpass reports timeouts inside a successful response
            if "runtime error" in data.get("remark", ""):
                raise UpstreamError(f"{url}: {data['remark']}")
            return parse_grounds(data["elements"], lat, lon)
        except OSError as error:
            print(f"overpass attempt failed: {error}")
            errors.append(str(error))
            time.sleep(1)
    raise OSError("ground search failed: " + " | ".join(errors))


def fallback(lat, lon, radius_km):
    """Smaller, rougher list from Nominatim when every Overpass server fails."""
    dlat = radius_km / 111
    dlon = radius_km / (111 * max(math.cos(math.radians(lat)), 0.01))
    query = urllib.parse.urlencode({"q": "cricket ground", "format": "jsonv2", "limit": 20, "bounded": 1,
                                    "viewbox": f"{lon - dlon},{lat + dlat},{lon + dlon},{lat - dlat}"})
    results = _json(f"{NOMINATIM}/search?{query}")
    if not isinstance(results, list):
        raise UpstreamError("Nominatim: unexpected reply")
    elements = []
    for p in results:
        try:
            text = (p.get("display_name") or "").lower()
            elements.append({"lat": float(p["lat"]), "lon": float(p["lon"]),
                             "tags": {"name": p.get("name") or (p.get("display_name") or "").split(",")[0],
                                      "sport": "cricket" if "cricket" in text else ""}})
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return parse_grounds(elements, lat, lon)


def parse_grounds(elements, lat, lon):
    found = []
    for e in elements:
        tags = e.get("tags") or {}
        point = e.get("center") or e
        if "lat" not in point or tags.get("access") == "no":
            continue
        cricket = "cricket" in tags.get("sport", "")
        found.append({"name": tags.get("name:en") or tags.get("name") or "Unnamed cricket pitch",
                      "lat": point["lat"], "lon": point["lon"], "cricket": cricket,
                      "private": tags.get("access") == "private",
                      "fromYouKm": round(distance_km(lat, lon, point["lat"], point["lon"]), 1)})
    found.sort(key=lambda g: (not g["cricket"], g["name"].startswith("Unnamed"), g["fromYouKm"]))
    unique = []
    for g in found:
        key = re.sub(r"\W", "", g["name"].lower())
        if not any(_same(g, key, u) for u in unique):
            unique.append(g)
    unique = unique[:MAX_GROUNDS]
    seen = {}
    for g in unique:  # names identify grounds in the results, so keep them distinct
        base = g["name"]
        seen[base] = seen.get(base, 0) + 1
        if seen[base] > 1:
            g["name"] = f"{base} ({seen[base]})"
    return unique


def _same(g, key, other):
    km = distance_km(g["lat"], g["lon"], other["lat"], other["lon"])
    return km < 0.08 or (km < 0.5 and key == re.sub(r"\W", "", other["name"].lower()))


def search(text):
    query = urllib.parse.urlencode({"q": text, "format": "jsonv2", "limit": 5})
    return [{"name": p["display_name"], "lat": float(p["lat"]), "lon": float(p["lon"])}
            for p in _json(f"{NOMINATIM}/search?{query}")]


def name_of(lat, lon):
    query = urllib.parse.urlencode({"lat": lat, "lon": lon, "zoom": 14, "format": "jsonv2"})
    address = _json(f"{NOMINATIM}/reverse?{query}").get("address", {})
    parts = [address.get(k) for k in ("suburb", "village", "town", "city", "state_district", "state")]
    return ", ".join(list(dict.fromkeys(p for p in parts if p))[:2])
