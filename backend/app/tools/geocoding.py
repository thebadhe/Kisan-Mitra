from .models import LocateArgs, Locations, Place
from .public_http import get_json

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
GEOCODING_SOURCE = "https://open-meteo.com/en/docs/geocoding-api"


async def geocode(http, args: LocateArgs) -> Locations:
    result = await get_json(http, GEOCODING_URL, "geocoding-api.open-meteo.com", {
        "name": args.location, "count": 8, "language": "en", "countryCode": "IN",
    })
    places = [Place.model_validate(place) for place in result.get("results", [])[:8]
              if place.get("country_code") == "IN"]
    return Locations(places=places)
