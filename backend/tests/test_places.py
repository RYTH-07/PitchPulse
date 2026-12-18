import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

import service
from data_logic import places

GOOD = {"elements": [{"lat": 12.99, "lon": 80.23, "tags": {"name": "Test Ground", "sport": "cricket", "leisure": "pitch"}}]}


def serve(status, body, kind="application/json"):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.send_response(status)
            self.send_header("content-type", kind)
            self.end_headers()
            self.wfile.write(body if isinstance(body, bytes) else json.dumps(body).encode())

        do_GET = do_POST

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/api/interpreter"


class Discover(unittest.TestCase):  # the Overpass provider, kept as discover_overpass
    def run_against(self, *replies):
        servers = [serve(*r) for r in replies]
        try:
            with mock.patch.object(places, "OVERPASS", [u for _, u in servers]), mock.patch("time.sleep"):
                return places.discover_overpass(13.0, 80.2, 5)
        finally:
            for server, _ in servers:
                server.shutdown()

    def test_good_reply(self):
        self.assertEqual(self.run_against((200, GOOD))[0]["name"], "Test Ground")

    def test_empty_area_is_not_an_error(self):
        with mock.patch.object(places, "_json", return_value={"elements": []}) as fetch:
            self.assertEqual(places.discover_overpass(13.0, 80.2, 5), [])
        fetch.assert_called_once()  # one Overpass reply was enough, and nothing went to the network

    def test_bad_replies_are_described_not_crashed(self):
        for reply in [(200, b""), (200, b"<html>Server too busy</html>", "text/html"),
                      (429, b"Too Many Requests", "text/plain"), (200, {"remark": "x"}),
                      (200, {"elements": [], "remark": "runtime error: Query timed out"})]:
            with self.assertRaises(OSError) as caught:
                self.run_against(reply)
            self.assertIn("ground search failed", str(caught.exception))
            self.assertTrue("127.0.0.1" in str(caught.exception) or "WinError" in str(caught.exception))  # which server, so the log is useful

    def test_second_mirror_rescues_first(self):
        with mock.patch.object(places, "_json", side_effect=[OSError("busy"), GOOD]), mock.patch("time.sleep"):
            self.assertEqual(places.discover_overpass(13.0, 80.2, 5)[0]["name"], "Test Ground")

class Fallback(unittest.TestCase):
    def test_uses_nominatim_when_overpass_fails(self):
        nominatim = [{"lat": "13.06", "lon": "80.28", "display_name": "Chepauk Cricket Ground, Chennai", "name": "Chepauk"}]
        with mock.patch.object(places, "discover", side_effect=OSError("down")), \
                mock.patch.object(places, "_json", return_value=nominatim), \
                mock.patch.object(service, "fetch_readings", return_value=[]), \
                mock.patch.object(places, "name_of", return_value="Chennai"):
            body = service.find(13.06, 80.27, 5, "key")
        self.assertEqual(body["grounds"][0]["ground"], "Chepauk")
        self.assertTrue(any("busy" in w for w in body["warnings"]))


BENGALURU = [
    {"lat": "12.935", "lon": "77.624", "name": "Cricket Ground", "display_name": "Cricket Ground, Koramangala, Bengaluru, Karnataka, India",
     "address": {"suburb": "Koramangala", "city": "Bengaluru"}},
    {"lat": "12.971", "lon": "77.640", "name": "Cricket Ground", "display_name": "Cricket Ground, Indiranagar, Bengaluru, Karnataka, India",
     "address": {"neighbourhood": "Indiranagar", "city": "Bengaluru"}},
    {"lat": "12.910", "lon": "77.650", "name": "Cricket Ground", "display_name": "Cricket Ground, HSR Layout, Bengaluru South, Bengaluru, India"},
    {"lat": "12.990", "lon": "77.560", "name": "Chinnaswamy Stadium", "display_name": "Chinnaswamy Stadium, Cubbon Park, Bengaluru, India",
     "address": {"suburb": "Cubbon Park"}},
]


class Naming(unittest.TestCase):
    def fallback(self, results=BENGALURU):
        with mock.patch.object(places, "_json", return_value=results) as fetch:
            grounds = places.fallback(12.95, 77.6, 10)
        return grounds, fetch.call_args.args[0]

    def test_nominatim_is_asked_for_address_details(self):
        _, url = self.fallback()
        self.assertIn("addressdetails=1", url)

    def test_generic_names_get_their_locality_not_a_number(self):
        names = {g["name"] for g in self.fallback()[0]}
        self.assertEqual(names, {"Cricket Ground \u2014 Koramangala", "Cricket Ground \u2014 Indiranagar",
                                 "Cricket Ground \u2014 HSR Layout", "Chinnaswamy Stadium"})
        self.assertFalse(any("(" in n for n in names))

    def test_every_ground_has_a_locality_and_named_grounds_keep_their_name(self):
        by_name = {g["name"]: g for g in self.fallback()[0]}
        self.assertEqual(by_name["Chinnaswamy Stadium"]["locality"], "Cubbon Park")
        self.assertEqual(by_name["Cricket Ground \u2014 HSR Layout"]["locality"], "HSR Layout")  # from display_name
        self.assertTrue(all("locality" in g for g in by_name.values()))

    def test_overpass_tags_supply_the_locality(self):
        elements = [{"lat": 12.9, "lon": 77.6, "tags": {"name": "Ground", "sport": "cricket", "addr:suburb": "Jayanagar"}},
                    {"lat": 12.95, "lon": 77.65, "tags": {"sport": "cricket", "addr:neighbourhood": "Domlur"}}]
        names = [g["name"] for g in places.parse_grounds(elements, 12.9, 77.6)]
        self.assertEqual(sorted(names), ["Domlur Cricket Ground", "Ground \u2014 Jayanagar"])

    def test_nominatim_is_asked_for_extratags(self):
        self.assertIn("extratags=1", self.fallback()[1])

    def test_without_any_locality_names_still_stay_distinct(self):
        elements = [{"lat": 12.9 + i / 50, "lon": 77.6, "tags": {"name": "Cricket Ground", "sport": "cricket"}} for i in range(3)]
        grounds = places.parse_grounds(elements, 12.9, 77.6)
        self.assertEqual(len({g["name"] for g in grounds}), 3)
        self.assertFalse(any(g["name"].endswith(("(2)", "(3)")) for g in grounds))
        self.assertTrue(all(g["locality"] == "" for g in grounds))  # never guessed

    def test_locality_reaches_the_api_response(self):
        with mock.patch.object(places, "discover", side_effect=OSError("down")), \
                mock.patch.object(places, "_json", return_value=BENGALURU), \
                mock.patch.object(service, "fetch_readings", return_value=[]), \
                mock.patch.object(places, "name_of", return_value="Bengaluru"):
            body = service.find(12.95, 77.6, 10, "key")
        self.assertIn("Koramangala", {g["locality"] for g in body["grounds"]})


class Details(unittest.TestCase):
    def test_every_ground_has_details_with_a_map_link(self):
        with mock.patch.object(places, "_json", return_value=BENGALURU):
            grounds = places.fallback(12.95, 77.6, 10)
        for g in grounds:
            self.assertEqual(set(g["details"]), {"locality", "address", "venueType", "tags", "mapUrl"})
            self.assertEqual(g["details"]["mapUrl"],
                             f"https://www.openstreetmap.org/?mlat={g['lat']}&mlon={g['lon']}#map=17/{g['lat']}/{g['lon']}")
        by_name = {g["name"]: g["details"] for g in grounds}
        koramangala = by_name["Cricket Ground \u2014 Koramangala"]
        self.assertEqual(koramangala["locality"], "Koramangala, Bengaluru")
        self.assertEqual(koramangala["address"], "Koramangala, Bengaluru, Karnataka")
        self.assertEqual(koramangala["venueType"], "Cricket Ground")
        self.assertEqual(by_name["Chinnaswamy Stadium"]["venueType"], "Stadium")

    def test_nominatim_extratags_become_playability_tags(self):
        result = dict(BENGALURU[0], extratags={"surface": "grass", "lit": "yes", "access": "public",
                                               "operator": "BBMP", "wikidata": "Q1"})
        with mock.patch.object(places, "_json", return_value=[result]):
            tags = places.fallback(12.95, 77.6, 10)[0]["details"]["tags"]
        self.assertEqual(tags, {"surface": "grass", "lit": "yes", "access": "public", "operator": "BBMP"})

    def test_missing_tags_are_never_invented(self):
        with mock.patch.object(places, "_json", return_value=BENGALURU[:1]):
            self.assertEqual(places.fallback(12.95, 77.6, 10)[0]["details"]["tags"], {})

    def test_overpass_tags_fill_details(self):
        element = {"lat": 12.9, "lon": 77.6, "tags": {
            "name": "Peenya Cricket Ground", "sport": "cricket", "leisure": "pitch", "surface": "grass",
            "lit": "yes", "access": "yes", "operator": "KSCA", "addr:suburb": "Peenya", "addr:city": "Bengaluru",
            "addr:street": "1st Main", "highway": "ignored"}}
        details = places.parse_grounds([element], 12.9, 77.6)[0]["details"]
        self.assertEqual(details["locality"], "Peenya, Bengaluru")
        self.assertEqual(details["address"], "1st Main, Peenya, Bengaluru")
        self.assertEqual(details["tags"], {"surface": "grass", "lit": "yes", "access": "yes", "operator": "KSCA"})
        self.assertEqual(details["venueType"], "Cricket Ground")

    def test_same_name_same_area_is_told_apart_by_street_or_position(self):
        tags = {"name": "Cricket Ground", "sport": "cricket", "addr:suburb": "Peenya"}
        elements = [{"lat": 12.9, "lon": 77.6, "tags": dict(tags, **{"addr:street": "1st Main"})},
                    {"lat": 12.95, "lon": 77.6, "tags": dict(tags, **{"addr:street": "2nd Main"})},
                    {"lat": 13.0, "lon": 77.6, "tags": tags}, {"lat": 13.05, "lon": 77.6, "tags": tags}]
        names = [g["name"] for g in places.parse_grounds(elements, 12.9, 77.6)]
        self.assertEqual(len(set(names)), 4)
        self.assertFalse(any("(2)" in n or "(3)" in n for n in names))

    def test_details_reach_the_api_response(self):
        with mock.patch.object(places, "discover", side_effect=OSError("down")), \
                mock.patch.object(places, "_json", return_value=BENGALURU), \
                mock.patch.object(service, "fetch_readings", return_value=[]), \
                mock.patch.object(places, "name_of", return_value="Bengaluru"):
            body = service.find(12.95, 77.6, 10, "key")
        self.assertTrue(all(g["details"]["mapUrl"] for g in body["grounds"]))


class Refresh(unittest.TestCase):
    def setUp(self):
        from data_logic import cache
        cache._memory.clear()

    def run_find(self, **kwargs):
        with mock.patch.object(places, "discover", return_value=[{
                "name": "A", "locality": "", "details": {}, "lat": 13.0, "lon": 80.2, "cricket": True,
                "private": False, "fromYouKm": 0}]) as discover, \
                mock.patch.object(places, "name_of", return_value="Chennai"), \
                mock.patch("data_logic.openaq._fetch_readings", return_value=[]) as readings:
            service.find(13.0, 80.2, 5, "key", **kwargs)
        return discover.call_count, readings.call_count

    def test_normal_loads_are_cached_and_refresh_goes_live(self):
        self.assertEqual(self.run_find(), (1, 1))
        self.assertEqual(self.run_find(), (0, 0))  # served from the cache
        self.assertEqual(self.run_find(refresh=True), (1, 1))  # forced live
        self.assertEqual(self.run_find(), (0, 0))  # and the fresh copy is what gets cached


class Handler(unittest.TestCase):
    def call(self, params):
        import api_lambda
        with mock.patch.dict("os.environ", {"OPENAQ_API_KEY": "k"}), \
                mock.patch.object(api_lambda, "find", return_value={"grounds": []}) as find:
            reply = api_lambda.handler({"queryStringParameters": params}, None)
        return reply, find

    def test_refresh_flag_is_passed_on(self):
        for value, expected in [("1", True), ("true", True), ("0", False), (None, False)]:
            params = {"lat": "13", "lon": "80"} | ({"refresh": value} if value is not None else {})
            _, find = self.call(params)
            self.assertIs(find.call_args.kwargs["refresh"], expected)

    def test_bad_input_is_a_400(self):
        for params in [None, {"lat": "x", "lon": "80"}, {"lat": "99", "lon": "80"}]:
            reply, find = self.call(params)
            self.assertEqual(reply["statusCode"], 400)
            find.assert_not_called()


CHENNAI_AWS = {"ResultItems": [
    {"PlaceId": "p1", "Title": "M. A. Chidambaram Stadium", "Position": [80.2793, 13.0628],
     "Address": {"Label": "Wallajah Rd, Chepauk, Chennai 600005, India", "District": "Chepauk", "Locality": "Chennai"}},
    {"PlaceId": "p2", "Title": "Guru Nanak College Cricket Ground", "Position": [80.2206, 12.9972],
     "Address": {"Label": "Velachery, Chennai, India", "Locality": "Chennai"}},
    {"PlaceId": "p3", "Title": "Far Away Ground", "Position": [77.59, 12.97], "Address": {"Locality": "Bengaluru"}},
    {"Title": "No Id Or Position"}]}


class AmazonLocation(unittest.TestCase):
    def discover(self, response=CHENNAI_AWS, radius=15):
        client = mock.Mock()
        client.search_text.return_value = response
        with mock.patch.object(places, "_aws_client", return_value=client):
            return places.discover(13.04, 80.25, radius), client

    def test_asks_for_cricket_grounds_biased_to_lon_lat(self):
        _, client = self.discover()
        client.search_text.assert_called_once_with(QueryText="cricket ground", BiasPosition=[80.25, 13.04], MaxResults=10)

    def test_results_become_grounds_with_details(self):
        grounds, _ = self.discover()
        by_name = {g["name"]: g for g in grounds}
        chepauk = by_name["M. A. Chidambaram Stadium"]
        self.assertEqual((chepauk["id"], chepauk["lat"], chepauk["lon"]), ("p1", 13.0628, 80.2793))
        self.assertEqual(chepauk["details"], {
            "locality": "Chepauk", "address": "Wallajah Rd, Chepauk, Chennai 600005, India",
            "venueType": "Cricket Ground", "tags": {},
            "mapUrl": "https://www.openstreetmap.org/?mlat=13.0628&mlon=80.2793#map=17/13.0628/80.2793"})
        self.assertEqual(by_name["Guru Nanak College Cricket Ground"]["details"]["locality"], "Chennai")  # no District

    def test_results_outside_the_radius_are_dropped(self):
        names = {g["name"] for g in self.discover()[0]}
        self.assertNotIn("Far Away Ground", names)
        self.assertEqual({g["name"] for g in self.discover(radius=1)[0]}, set())  # both are > 1 km away

    def test_empty_reply_is_an_empty_list(self):
        self.assertEqual(self.discover({})[0], [])

    def test_missing_boto3_raises_oserror(self):
        with mock.patch.dict("sys.modules", {"boto3": None}), self.assertRaises(OSError):
            places.discover(13.04, 80.25, 5)

    @unittest.skipUnless(places._aws_errors(), "botocore not installed")
    def test_aws_errors_become_oserror_and_service_uses_nominatim(self):
        from botocore.exceptions import NoCredentialsError
        client = mock.Mock()
        client.search_text.side_effect = NoCredentialsError()
        nominatim = [{"lat": "13.06", "lon": "80.28", "display_name": "Chepauk Cricket Ground, Chennai", "name": "Chepauk"}]
        with mock.patch.object(places, "_aws_client", return_value=client), \
                mock.patch.object(places, "_json", return_value=nominatim), \
                mock.patch.object(service, "fetch_readings", return_value=[]), \
                mock.patch.object(places, "name_of", return_value="Chennai"):
            from data_logic import cache
            cache._memory.clear()
            body = service.find(13.06, 80.27, 5, "key")
        self.assertEqual(body["grounds"][0]["ground"], "Chepauk")
        self.assertTrue(any("busy" in w for w in body["warnings"]))

    def test_aws_grounds_reach_the_api_response(self):
        from data_logic import cache
        cache._memory.clear()
        client = mock.Mock()
        client.search_text.return_value = CHENNAI_AWS
        with mock.patch.object(places, "_aws_client", return_value=client), \
                mock.patch.object(service, "fetch_readings", return_value=[]), \
                mock.patch.object(places, "name_of", return_value="Chennai"):
            body = service.find(13.04, 80.25, 15, "key")
        first = next(g for g in body["grounds"] if g["ground"] == "M. A. Chidambaram Stadium")
        self.assertEqual((first["id"], first["details"]["venueType"]), ("p1", "Cricket Ground"))


if __name__ == "__main__":
    unittest.main()
