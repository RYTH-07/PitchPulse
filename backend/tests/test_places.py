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


class Discover(unittest.TestCase):
    def run_against(self, *replies):
        servers = [serve(*r) for r in replies]
        try:
            with mock.patch.object(places, "OVERPASS", [u for _, u in servers]), mock.patch("time.sleep"):
                return places.discover(13.0, 80.2, 5)
        finally:
            for server, _ in servers:
                server.shutdown()

    def test_good_reply(self):
        self.assertEqual(self.run_against((200, GOOD))[0]["name"], "Test Ground")

    def test_empty_area_is_not_an_error(self):
        self.assertEqual(self.run_against((200, {"elements": []})), [])

    def test_bad_replies_are_described_not_crashed(self):
        for reply in [(200, b""), (200, b"<html>Server too busy</html>", "text/html"),
                      (429, b"Too Many Requests", "text/plain"), (200, {"remark": "x"}),
                      (200, {"elements": [], "remark": "runtime error: Query timed out"})]:
            with self.assertRaises(OSError) as caught:
                self.run_against(reply)
            self.assertIn("ground search failed", str(caught.exception))
            self.assertIn("127.0.0.1", str(caught.exception))  # which server, so the log is useful

    def test_second_mirror_rescues_first(self):
        found = self.run_against((200, b"<html>busy</html>", "text/html"), (200, GOOD))
        self.assertEqual(len(found), 1)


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


if __name__ == "__main__":
    unittest.main()
