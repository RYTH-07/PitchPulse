import unittest

from api_lambda import handler
from data_logic.openaq import _nearest
from data_logic.places import parse_grounds


class Location(unittest.TestCase):
    def test_bad_input_is_rejected(self):
        for params in ({}, {"lat": "99", "lon": "0"}, {"lat": "nan", "lon": "0"},
                       {"lat": "1", "lon": "1", "radius": "500"}, {"q": "a"}):
            self.assertEqual(handler({"queryStringParameters": params}, None)["statusCode"], 400, params)

    def test_duplicates_are_merged(self):
        e = {"lat": 11.0, "lon": 77.0, "tags": {"name": "A", "sport": "cricket", "leisure": "pitch"}}
        self.assertEqual(len(parse_grounds([e, {**e, "lat": 11.001}], 11, 77)), 1)

    def test_only_nearby_stations_are_chosen(self):
        s = lambda i, lat: {"id": i, "coordinates": {"latitude": lat, "longitude": 77}}
        chosen = _nearest([s(1, 11.01), s(2, 12.0)], [{"lat": 11, "lon": 77}])
        self.assertEqual([x["id"] for x in chosen], [1])
