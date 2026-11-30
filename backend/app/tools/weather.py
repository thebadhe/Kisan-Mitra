from .models import ForecastDay, Weather, WeatherArgs
from .public_http import get_json
from .registry import ToolFailure

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
WEATHER_SOURCE = "https://open-meteo.com/"


async def forecast(http, args: WeatherArgs) -> Weather:
    data = await get_json(http, WEATHER_URL, "api.open-meteo.com", {
        "latitude": args.latitude, "longitude": args.longitude, "forecast_days": args.forecast_days,
        "timezone": "Asia/Kolkata", "current": "temperature_2m,relative_humidity_2m,precipitation",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
    })
    if data["timezone"] != "Asia/Kolkata":
        raise ToolFailure("invalid_response")
    daily = data["daily"]
    forecast = [ForecastDay(date=day, maximum=maximum, minimum=minimum, rain_probability=rain)
                for day, maximum, minimum, rain in zip(
                    daily["time"], daily["temperature_2m_max"], daily["temperature_2m_min"],
                    daily["precipitation_probability_max"], strict=True)]
    return Weather(timezone=data["timezone"], current=data["current"], forecast=forecast)
