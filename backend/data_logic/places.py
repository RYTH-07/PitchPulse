"""Amazon Location Service (geo-places) for grounds and places, with OpenStreetMap fallback."""
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from .rules import distance_km

AGENT = {"User-Agent": "ClearAirWindow/1.0 (campus cricket air-quality app)"}
OVERPASS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
NOMINATIM = "https://nominatim.openstreetmap.org"
MAX_GROUNDS = 25
AWS_MAX_RESULTS = 10
DEFAULT_BIAS_LON_LAT = [80.2707, 13.0827]  # Chennai / South India anchor required by geo-places SearchText


class UpstreamError(OSError):
    """The service answered, but not with usable data."""


def _snippet(raw):
    return " ".join(raw.decode("utf-8", "replace").split())[:200]


def _json(url, data=None):
    """Fetch JSON from OpenStreetMap endpoints when used as fallback."""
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


def _aws_client():
    try:
        import boto3  # not needed for local OSM-only runs
    except ImportError as error:
        raise UpstreamError(f"boto3 is not installed: {error}") from None
    return boto3.client("geo-places")  # Lambda's execution role signs the calls


def _aws_errors():
    try:
        from botocore.exceptions import BotoCoreError, ClientError
    except ImportError:
        return ()
    return (BotoCoreError, ClientError)


def discover(lat, lon, radius_km):
    """Discover cricket grounds via Amazon Location Service Places (`geo-places`)."""
    try:
        response = _aws_client().search_text(
            QueryText="cricket ground",
            BiasPosition=[lon, lat],  # AWS geo-places expects [lon, lat]
            MaxResults=AWS_MAX_RESULTS,
            IntendedUse="Storage",  # results are cached for 24 hours, which SingleUse does not allow
        )
    except _aws_errors() as error:
        raise UpstreamError(f"Amazon Location search failed: {error}") from error

    elements = []
    for item in response.get("ResultItems", []):
        try:
            place_lon, place_lat = item["Position"]
            if distance_km(lat, lon, place_lat, place_lon) * 1000 > radius_km * 1000:
                continue
            address = item.get("Address") or {}
            locality = _clean(address.get("District") or address.get("Locality"))
            elements.append({
                "id": item["PlaceId"],
                "lat": place_lat,
                "lon": place_lon,
                "locality": locality,
                "tags": {"name": item["Title"], "sport": "cricket"},
                "details": {
                    "locality": locality,
                    "address": _clean(address.get("Label")),
                    "venueType": "Cricket Ground",
                    "tags": {},
                },
            })
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return parse_grounds(elements, lat, lon)


def discover_overpass(lat, lon, radius_km):
    """Optional Overpass API lookup."""
    area = f"(around:{int(radius_km * 1000)},{lat},{lon})"
    query = (
        "[out:json][timeout:18];("
        f'nwr["sport"~"cricket"]["leisure"]{area};'
        f'nwr["leisure"~"^(stadium|sports_centre|pitch)$"]["name"][!"sport"]{area};'
        f'nwr["leisure"~"^(stadium|pitch)$"]["name"]["sport"="multi"]{area};'
        f'nwr["landuse"="recreation_ground"]["name"]{area};'
        ");out center tags;"
    )
    body = urllib.parse.urlencode({"data": query}).encode()
    errors, started = [], time.monotonic()
    for url in OVERPASS:
        if time.monotonic() - started > 35:
            break
        try:
            data = _json(url, body)
            if not isinstance(data, dict) or not isinstance(data.get("elements"), list):
                raise UpstreamError(f"{url}: reply has no 'elements' list")
            if "runtime error" in data.get("remark", ""):
                raise UpstreamError(f"{url}: {data['remark']}")
            return parse_grounds(data["elements"], lat, lon)
        except OSError as error:
            print(f"overpass attempt failed: {error}")
            errors.append(str(error))
            time.sleep(1)
    raise OSError("ground search failed: " + " | ".join(errors))


def fallback(lat, lon, radius_km):
    """Fallback ground discovery via Nominatim if Amazon Location Service fails."""
    dlat = radius_km / 111
    dlon = radius_km / (111 * max(math.cos(math.radians(lat)), 0.01))
    query = urllib.parse.urlencode({
        "q": "cricket ground",
        "format": "jsonv2",
        "limit": 20,
        "bounded": 1,
        "addressdetails": 1,
        "extratags": 1,
        "viewbox": f"{lon - dlon},{lat + dlat},{lon + dlon},{lat - dlat}",
    })
    results = _json(f"{NOMINATIM}/search?{query}")
    if not isinstance(results, list):
        raise UpstreamError("Nominatim: unexpected reply")
    elements = []
    for p in results:
        try:
            text = (p.get("display_name") or "").lower()
            name = p.get("name") or (p.get("display_name") or "").split(",")[0]
            tags = {k: v for k, v in (p.get("extratags") or {}).items() if isinstance(v, str)}
            tags["name"] = name
            tags["sport"] = tags.get("sport") or ("cricket" if "cricket" in text else "")
            if p.get("category") == "leisure" and p.get("type") in LEISURE_TYPES:
                tags.setdefault("leisure", p["type"])
            elements.append({
                "lat": float(p["lat"]),
                "lon": float(p["lon"]),
                "locality": locality_from_nominatim(p, name),
                "city": city_from_nominatim(p),
                "display_name": p.get("display_name") or "",
                "tags": tags,
            })
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return parse_grounds(elements, lat, lon)


GENERIC_NAMES = {
    "cricket ground", "ground", "stadium", "pitch", "play ground",
    "playground", "sports ground", "cricket pitch", "cricket field",
}
SEPARATOR = " \u2014 "
OSM_LOCALITY_TAGS = (
    "addr:suburb", "addr:neighbourhood", "addr:quarter", "addr:locality",
    "addr:place", "addr:village", "addr:town", "addr:hamlet", "addr:city",
)
NOMINATIM_LOCALITY_KEYS = (
    "suburb", "neighbourhood", "quarter", "residential",
    "city_district", "hamlet", "village", "town", "city",
)


def _clean(text):
    return " ".join(str(text or "").split())


def _place_part(value):
    if isinstance(value, dict):
        return _clean(value.get("Name"))
    return _clean(value)


def is_generic(name):
    return re.sub(r"[^a-z ]", "", _clean(name).lower()).strip() in GENERIC_NAMES


def locality_from_tags(tags):
    for key in OSM_LOCALITY_TAGS:
        if _clean(tags.get(key)):
            return _clean(tags[key])
    return ""


def locality_from_nominatim(place, name):
    address = place.get("address") or {}
    for key in NOMINATIM_LOCALITY_KEYS:
        value = _clean(address.get(key))
        if value and value.lower() != name.lower():
            return value
    for part in (place.get("display_name") or "").split(",")[1:]:
        part = _clean(part)
        if part and part.lower() != name.lower() and not re.fullmatch(r"[\d\s-]+", part):
            return part
    return ""


LEISURE_TYPES = {"stadium", "pitch", "sports_centre", "recreation_ground"}
CITY_TAGS = ("addr:city", "addr:town", "addr:village")
CITY_KEYS = ("city", "town", "village", "municipality", "state_district")
PLAYABILITY_TAGS = ("surface", "lit", "access", "operator")


def city_from_nominatim(place):
    address = place.get("address") or {}
    return next((_clean(address[k]) for k in CITY_KEYS if _clean(address.get(k))), "")


def _short_address(e, tags, name, locality, city):
    if e.get("display_name"):
        parts = [_clean(p) for p in e["display_name"].split(",")]
        if parts and parts[0].lower() == name.lower():
            parts = parts[1:]
        parts = [p for p in parts if p and not re.fullmatch(r"[\d\s-]+", p)]
        return ", ".join(parts[:3])
    street = " ".join(x for x in (_clean(tags.get("addr:housenumber")), _clean(tags.get("addr:street"))) if x)
    return ", ".join(dict.fromkeys(p for p in (street, locality, city) if p))


def venue_type(tags, name):
    leisure = tags.get("leisure", "")
    if leisure == "stadium" or "stadium" in name.lower():
        return "Stadium"
    if "cricket" in tags.get("sport", "") or "cricket" in name.lower():
        return "Cricket Ground"
    return {"sports_centre": "Sports Centre", "recreation_ground": "Recreation Ground"}.get(leisure, "Sports Pitch")


def build_details(e, tags, name, locality, lat, lon):
    city = _clean(e.get("city")) or next((_clean(tags[k]) for k in CITY_TAGS if _clean(tags.get(k))), "")
    area = ", ".join(dict.fromkeys(p for p in (locality, city) if p))
    return {
        "locality": area,
        "address": _short_address(e, tags, name, locality, city),
        "venueType": venue_type(tags, name),
        "tags": {k: _clean(tags[k]) for k in PLAYABILITY_TAGS if _clean(tags.get(k))},
        "mapUrl": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}",
    }


def parse_grounds(elements, lat, lon):
    found = []
    for e in elements:
        tags = e.get("tags") or {}
        point = e.get("center") or e
        if "lat" not in point or tags.get("access") == "no":
            continue
        cricket = "cricket" in tags.get("sport", "")
        name = _clean(tags.get("name:en") or tags.get("name"))
        locality = _clean(e.get("locality")) or locality_from_tags(tags)
        osm_name = name
        if not name:
            name = (
                f"{locality} {'Cricket Ground' if cricket else 'Sports Ground'}"
                if locality
                else "Unnamed cricket pitch"
            )
        elif is_generic(name) and locality:
            name = f"{name}{SEPARATOR}{locality}"
        details = e.get("details") or build_details(e, tags, osm_name, locality, point["lat"], point["lon"])
        found.append({
            "name": name,
            "locality": locality,
            "details": details,
            "lat": point["lat"],
            "lon": point["lon"],
            "cricket": cricket,
            "private": tags.get("access") == "private",
            "fromYouKm": round(distance_km(lat, lon, point["lat"], point["lon"]), 1),
            **({"id": e["id"]} if e.get("id") else {}),
        })
    found.sort(key=lambda g: (not g["cricket"], g["name"].startswith("Unnamed"), g["fromYouKm"]))
    unique = []
    for g in found:
        key = re.sub(r"\W", "", g["name"].lower())
        if not any(_same(g, key, u) for u in unique):
            unique.append(g)
    unique = unique[:MAX_GROUNDS]
    counts = {}
    for g in unique:
        counts[g["name"]] = counts.get(g["name"], 0) + 1
    for g in unique:
        if counts[g["name"]] > 1:
            street = g["details"]["address"].split(",")[0]
            g["name"] = (
                f"{g['name']}{SEPARATOR}{street}"
                if street and street != g["locality"]
                else f"{g['name']} ({g['lat']:.4f}, {g['lon']:.4f})"
            )
    seen = set()
    for g in unique:
        if g["name"] in seen:
            g["name"] = f"{g['name']} ({g['lat']:.4f}, {g['lon']:.4f})"
        seen.add(g["name"])
    return unique


def _same(g, key, other):
    km = distance_km(g["lat"], g["lon"], other["lat"], other["lon"])
    return km < 0.08 or (km < 0.5 and key == re.sub(r"\W", "", other["name"].lower()))


def search(text, bias_lat=None, bias_lon=None):
    """Forward geocode a searched area/city via Amazon Location Service (`geo-places`)."""
    bias = (
        [float(bias_lon), float(bias_lat)]
        if bias_lat is not None and bias_lon is not None
        else DEFAULT_BIAS_LON_LAT
    )
    try:
        response = _aws_client().search_text(
            QueryText=text,
            BiasPosition=bias,
            Filter={"IncludeCountries": ["IND"]},
            MaxResults=5,
        )
    except _aws_errors() as error:
        raise UpstreamError(f"Amazon Location place search failed: {error}") from error
    results = []
    for item in response.get("ResultItems", []):
        try:
            place_lon, place_lat = item["Position"]
            label = _clean((item.get("Address") or {}).get("Label") or item.get("Title"))
            if label:
                results.append({"name": label, "lat": float(place_lat), "lon": float(place_lon)})
        except (KeyError, TypeError, ValueError):
            continue
    return results


def name_of(lat, lon):
    """Reverse geocode coordinates to a readable area name via Amazon Location Service (`geo-places`)."""
    try:
        response = _aws_client().reverse_geocode(QueryPosition=[lon, lat], MaxResults=1)
    except _aws_errors() as error:
        raise UpstreamError(f"Amazon Location reverse geocode failed: {error}") from error
    items = response.get("ResultItems") or []
    if not items:
        return ""
    address = items[0].get("Address") or {}
    parts = [_place_part(address.get(k)) for k in ("District", "Locality", "SubRegion", "Region")]
    return ", ".join(list(dict.fromkeys(p for p in parts if p))[:2])