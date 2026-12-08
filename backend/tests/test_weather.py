import unittest
from unittest.mock import patch

from fastapi import HTTPException

from backend.app.api.routes import weather


def forecast_payload() -> dict:
    return {
        "current": {
            "temperature_2m": 27.4,
            "relative_humidity_2m": 63,
            "apparent_temperature": 29.1,
            "wind_speed_10m": 12.6,
            "weather_code": 2,
            "time": "2026-10-27T14:00",
        },
        "daily": {
            "time": ["2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30", "2026-10-31"],
            "temperature_2m_max": [30.2, 31.4, 29.5, 28.1, 27.8],
            "temperature_2m_min": [21.1, 22.3, 20.7, 19.8, 20.2],
            "precipitation_probability_max": [25, 60, 10, 0, 40],
            "weather_code": [2, 61, 0, 3, 51],
        },
    }


class WeatherRouteTests(unittest.TestCase):
    @patch("backend.app.api.routes.weather._fetch_json")
    def test_city_lookup_returns_current_conditions_and_five_day_shape(self, fetch_json):
        fetch_json.side_effect = [
            {
                "results": [
                    {
                        "name": "Hyderabad",
                        "country_code": "IN",
                        "latitude": 17.385,
                        "longitude": 78.4867,
                    }
                ]
            },
            forecast_payload(),
        ]

        result = weather.get_weather(city="Hyderabad", latitude=None, longitude=None)

        self.assertEqual(result["location"], "Hyderabad")
        self.assertEqual(result["country"], "IN")
        self.assertEqual(result["current"]["temperature"], 27)
        self.assertEqual(result["current"]["description"], "Partly cloudy")
        self.assertEqual(result["current"]["rain_probability"], 25)
        self.assertEqual(result["forecast"][1]["icon"], "rain")
        self.assertEqual(result["forecast"][1]["high"], 31)
        self.assertEqual(len(result["forecast"]), 5)
        self.assertEqual(fetch_json.call_count, 2)

    @patch("backend.app.api.routes.weather._fetch_json")
    def test_coordinates_skip_geocoding(self, fetch_json):
        fetch_json.return_value = forecast_payload()

        result = weather.get_weather(latitude=17.385, longitude=78.4867)

        self.assertEqual(result["location"], "Your location")
        self.assertEqual(fetch_json.call_count, 1)
        self.assertEqual(fetch_json.call_args.args[0], weather.FORECAST_URL)
        self.assertEqual(fetch_json.call_args.args[1]["latitude"], "17.385")

    @patch("backend.app.api.routes.weather._fetch_json")
    def test_unknown_city_returns_actionable_not_found_error(self, fetch_json):
        fetch_json.return_value = {"results": []}

        with self.assertRaises(HTTPException) as raised:
            weather.get_weather(city="Not a real place", latitude=None, longitude=None)

        self.assertEqual(raised.exception.status_code, 404)
        self.assertIn("Check the spelling", raised.exception.detail)

    def test_partial_coordinates_are_rejected(self):
        with self.assertRaises(HTTPException) as raised:
            weather.get_weather(city=None, latitude=17.385, longitude=None)

        self.assertEqual(raised.exception.status_code, 422)

    @patch("backend.app.api.routes.weather._fetch_json")
    def test_incomplete_provider_payload_returns_bad_gateway(self, fetch_json):
        fetch_json.side_effect = [{"results": [{"name": "Hyderabad", "latitude": 17, "longitude": 78}]}, {}]

        with self.assertRaises(HTTPException) as raised:
            weather.get_weather(city="Hyderabad", latitude=None, longitude=None)

        self.assertEqual(raised.exception.status_code, 502)
        self.assertIn("incomplete", raised.exception.detail)


if __name__ == "__main__":
    unittest.main()
