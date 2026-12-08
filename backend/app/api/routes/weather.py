
import json
import os
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api/weather", tags=["weather"])

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

CURRENT_FIELDS = (
    "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m"
)
DAILY_FIELDS = (
    "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
)

WEATHER_DESCRIPTIONS = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Drizzle",
    55: "Dense drizzle",
    56: "Freezing drizzle",
    57: "Heavy freezing drizzle",
    61: "Light rain",
    63: "Rain",
    65: "Heavy rain",
    66: "Freezing rain",
    67: "Heavy freezing rain",
    71: "Light snow",
    73: "Snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Light rain showers",
    81: "Rain showers",
    82: "Heavy rain showers",
    85: "Snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
    99: "Heavy thunderstorm with hail",
}


def _weather_icon(code: int) -> str:
    if code in {0, 1}:
        return "sun"
    if code in {2, 3}:
        return "cloud"
    if code in {45, 48}:
        return "fog"
    if code in {71, 73, 75, 77, 85, 86}:
        return "snow"
    if code in {95, 96, 99}:
        return "storm"
    if code >= 51:
        return "rain"
    return "cloud"


def _fetch_json(url: str, params: dict[str, str]) -> dict[str, Any]:
    query = urlencode(params)

    try:
        with urlopen(f"{url}?{query}", timeout=10) as response:
            payload = json.load(response)

            if not isinstance(payload, dict):
                raise HTTPException(
                    status_code=502,
                    detail="Weather provider returned an invalid response.",
                )

            return payload

    except HTTPError as error:
        raise HTTPException(
            status_code=502,
            detail="Weather provider request failed. Please try again shortly.",
        ) from error

    except (URLError, TimeoutError) as error:
        raise HTTPException(
            status_code=502,
            detail="Weather provider is unavailable. Please try again shortly.",
        ) from error

    except json.JSONDecodeError as error:
        raise HTTPException(
            status_code=502,
            detail="Weather provider returned an invalid response.",
        ) from error


def _resolve_location(
    city: str | None,
    latitude: float | None,
    longitude: float | None,
) -> tuple[dict[str, str], dict[str, str]]:

    if (latitude is None) != (longitude is None):
        raise HTTPException(
            status_code=422,
            detail="Provide both latitude and longitude to look up a location.",
        )

    if latitude is not None and longitude is not None:
        return (
            {
                "latitude": str(latitude),
                "longitude": str(longitude),
            },
            {
                "name": "Your location",
                "country": "",
            },
        )

    requested_city = (
        city or os.getenv("WEATHER_CITY", "Hyderabad")
    ).strip()

    if not requested_city:
        raise HTTPException(
            status_code=422,
            detail="Enter a city to look up its weather.",
        )

    geocoding = _fetch_json(
        GEOCODING_URL,
        {
            "name": requested_city,
            "count": "1",
            "language": "en",
            "format": "json",
        },
    )

    results = geocoding.get("results", [])

    if not isinstance(results, list):
        raise HTTPException(
            status_code=502,
            detail="Weather provider returned incomplete location data.",
        )

    if not results:
        raise HTTPException(
            status_code=404,
            detail=f"No weather location found for '{requested_city}'. Check the spelling and try again.",
        )

    try:
        location = results[0]

        location_params = {
            "latitude": str(location["latitude"]),
            "longitude": str(location["longitude"]),
        }

        location_details = {
            "name": str(location["name"]),
            "country": str(location.get("country_code", "")),
        }

    except (KeyError, TypeError) as error:
        raise HTTPException(
            status_code=502,
            detail="Weather provider returned incomplete location data.",
        ) from error

    return location_params, location_details


@router.get("")
def get_weather(
    city: str | None = Query(
        default=None,
        min_length=1,
        max_length=100,
    ),
    latitude: float | None = Query(
        default=None,
        ge=-90,
        le=90,
    ),
    longitude: float | None = Query(
        default=None,
        ge=-180,
        le=180,
    ),
) -> dict[str, Any]:

    location_params, location = _resolve_location(
        city,
        latitude,
        longitude,
    )

    forecast = _fetch_json(
        FORECAST_URL,
        {
            **location_params,
            "current": CURRENT_FIELDS,
            "daily": DAILY_FIELDS,
            "forecast_days": "5",
            "timezone": "auto",
            "temperature_unit": "celsius",
            "wind_speed_unit": "kmh",
        },
    )

    try:
        current = forecast["current"]
        daily = forecast["daily"]

        forecast_days = [
            {
                "date": day,
                "high": round(daily["temperature_2m_max"][index]),
                "low": round(daily["temperature_2m_min"][index]),
                "rain_probability": (
                    daily["precipitation_probability_max"][index] or 0
                ),
                "description": WEATHER_DESCRIPTIONS.get(
                    daily["weather_code"][index],
                    "Variable conditions",
                ),
                "icon": _weather_icon(
                    daily["weather_code"][index]
                ),
            }
            for index, day in enumerate(daily["time"])
        ]

        rain_probability = (
            forecast_days[0]["rain_probability"]
            if forecast_days
            else 0
        )

        current_code = current["weather_code"]

        result = {
            "location": location["name"],
            "country": location["country"],
            "current": {
                "temperature": round(current["temperature_2m"]),
                "feels_like": round(current["apparent_temperature"]),
                "description": WEATHER_DESCRIPTIONS.get(
                    current_code,
                    "Variable conditions",
                ),
                "icon": _weather_icon(current_code),
                "humidity": current["relative_humidity_2m"],
                "wind_speed": round(
                    current["wind_speed_10m"],
                    1,
                ),
                "rain_probability": rain_probability,
            },
            "forecast": forecast_days,
        }

    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise HTTPException(
            status_code=502,
            detail="Weather provider returned incomplete forecast data.",
        ) from error

    return result
