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


def discover_overpass(lat, lon, radius_km):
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


AWS_MAX_RESULTS = 10


def _aws_client():
    try:
        import boto3  # not needed for local OSM-only runs
    except ImportError as error:
        raise UpstreamError(f"boto3 is not installed: {error}") from None
    return boto3.client("geo-places")  # Lambda's role signs the calls; locally it needs AWS credentials + region


def _aws_errors():
    try:
        from botocore.exceptions import BotoCoreError, ClientError  # NoCredentialsError is a BotoCoreError
    except ImportError:
        return ()
    return (BotoCoreError, ClientError)


def discover(lat, lon, radius_km):
    """Grounds from Amazon Location Service Places. Any AWS problem raises OSError, so the caller
    can use the Nominatim fallback()."""
    try:
        response = _aws_client().search_text(QueryText="cricket ground", BiasPosition=[lon, lat],  # [lon, lat]!
                                             MaxResults=AWS_MAX_RESULTS)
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
                "id": item["PlaceId"], "lat": place_lat, "lon": place_lon, "locality": locality,
                "tags": {"name": item["Title"], "sport": "cricket"},
                "details": {"locality": locality, "address": _clean(address.get("Label")),
                            "venueType": "Cricket Ground", "tags": {},
                            "mapUrl": f"https://www.openstreetmap.org/?mlat={place_lat}&mlon={place_lon}"
                                      f"#map=17/{place_lat}/{place_lon}"}})
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return parse_grounds(elements, lat, lon)


def fallback(lat, lon, radius_km):
    """Smaller, rougher list from Nominatim when every Overpass server fails."""
    dlat = radius_km / 111
    dlon = radius_km / (111 * max(math.cos(math.radians(lat)), 0.01))
    query = urllib.parse.urlencode({"q": "cricket ground", "format": "jsonv2", "limit": 20, "bounded": 1,
                                    "addressdetails": 1,  # suburb / neighbourhood, so names can say where
                                    "extratags": 1,  # surface, lit, access, operator when mappers added them
                                    "viewbox": f"{lon - dlon},{lat + dlat},{lon + dlon},{lat - dlat}"})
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
            elements.append({"lat": float(p["lat"]), "lon": float(p["lon"]),
                             "locality": locality_from_nominatim(p, name),
                             "city": city_from_nominatim(p),
                             "display_name": p.get("display_name") or "",
                             "tags": tags})
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return parse_grounds(elements, lat, lon)


# A name like "Cricket Ground" says nothing about where the ground is.
GENERIC_NAMES = {"cricket ground", "ground", "stadium", "pitch", "play ground", "playground", "sports ground",
                 "cricket pitch", "cricket field"}
SEPARATOR = " \u2014 "  # "Cricket Ground — Koramangala"
OSM_LOCALITY_TAGS = ("addr:suburb", "addr:neighbourhood", "addr:quarter", "addr:locality", "addr:place",
                     "addr:village", "addr:town", "addr:hamlet", "addr:city")
NOMINATIM_LOCALITY_KEYS = ("suburb", "neighbourhood", "quarter", "residential", "city_district", "hamlet",
                           "village", "town", "city")


def _clean(text):
    return " ".join(str(text or "").split())


def is_generic(name):
    return re.sub(r"[^a-z ]", "", _clean(name).lower()).strip() in GENERIC_NAMES


def locality_from_tags(tags):
    """Suburb or neighbourhood from OSM address tags. Empty when the mapper added none."""
    for key in OSM_LOCALITY_TAGS:
        if _clean(tags.get(key)):
            return _clean(tags[key])
    return ""


def locality_from_nominatim(place, name):
    """Suburb or neighbourhood from a Nominatim result: its address details, else its display_name."""
    address = place.get("address") or {}
    for key in NOMINATIM_LOCALITY_KEYS:
        value = _clean(address.get(key))
        if value and value.lower() != name.lower():
            return value
    for part in (place.get("display_name") or "").split(",")[1:]:  # the first part is the place itself
        part = _clean(part)
        if part and part.lower() != name.lower() and not re.fullmatch(r"[\d\s-]+", part):
            return part
    return ""


LEISURE_TYPES = {"stadium", "pitch", "sports_centre", "recreation_ground"}
CITY_TAGS = ("addr:city", "addr:town", "addr:village")
CITY_KEYS = ("city", "town", "village", "municipality", "state_district")
PLAYABILITY_TAGS = ("surface", "lit", "access", "operator")  # only ever copied from OSM, never invented


def city_from_nominatim(place):
    address = place.get("address") or {}
    return next((_clean(address[k]) for k in CITY_KEYS if _clean(address.get(k))), "")


def _short_address(e, tags, name, locality, city):
    """A short street / area line, from OSM's own words only."""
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
    return {"locality": area,
            "address": _short_address(e, tags, name, locality, city),
            "venueType": venue_type(tags, name),
            "tags": {k: _clean(tags[k]) for k in PLAYABILITY_TAGS if _clean(tags.get(k))},
            "mapUrl": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=17/{lat}/{lon}"}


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
        if not name:  # "Peenya Cricket Ground"
            name = (f"{locality} {'Cricket Ground' if cricket else 'Sports Ground'}" if locality
                    else "Unnamed cricket pitch")
        elif is_generic(name) and locality:  # "Cricket Ground \u2014 Koramangala"
            name = f"{name}{SEPARATOR}{locality}"
        details = e.get("details") or build_details(e, tags, osm_name, locality, point["lat"], point["lon"])
        found.append({"name": name, "locality": locality, "details": details,
                      "lat": point["lat"], "lon": point["lon"], "cricket": cricket,
                      "private": tags.get("access") == "private",
                      "fromYouKm": round(distance_km(lat, lon, point["lat"], point["lon"]), 1),
                      **({"id": e["id"]} if e.get("id") else {})})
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
    for g in unique:  # names identify grounds in the results, so keep them distinct
        if counts[g["name"]] > 1:
            street = g["details"]["address"].split(",")[0]
            g["name"] = f"{g['name']}{SEPARATOR}{street}" if street and street != g["locality"] else \
                f"{g['name']} ({g['lat']:.4f}, {g['lon']:.4f})"
    seen = set()
    for g in unique:  # still equal (same street): tell them apart by position, which is always unique
        if g["name"] in seen:
            g["name"] = f"{g['name']} ({g['lat']:.4f}, {g['lon']:.4f})"
        seen.add(g["name"])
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
