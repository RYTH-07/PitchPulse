"""Run from anywhere: python diagnose_overpass.py 13.260 80.027 5
Prints status, content-type and the start of the body for each Overpass server."""
import sys
import urllib.error
import urllib.parse
import urllib.request

lat, lon, km = (float(x) for x in (sys.argv[1:4] or ["13.26", "80.027", "5"]))
query = f'[out:json][timeout:18];nwr["sport"~"cricket"]["leisure"](around:{int(km * 1000)},{lat},{lon});out center tags;'
for url in ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://overpass.private.coffee/api/interpreter"]:
    request = urllib.request.Request(url, urllib.parse.urlencode({"data": query}).encode(),
                                     {"User-Agent": "PitchPulse-diagnose/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=25) as r:
            status, kind, body = r.status, r.headers.get("content-type"), r.read()
    except urllib.error.HTTPError as e:
        status, kind, body = e.code, e.headers.get("content-type"), e.read()
    except OSError as e:
        status, kind, body = "NETWORK ERROR", "", str(e).encode()
    print(f"\n{url}\n  status={status} type={kind} bytes={len(body)}\n  body starts: {body[:200]!r}")
