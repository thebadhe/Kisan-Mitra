from datetime import datetime, timedelta, timezone

from pydantic import ValidationError

from ..offline.intent_engine import normalize
from .models import MarketArgs, MarketPrices, PriceRecord
from .public_http import get_json
from .registry import ToolFailure

IST = timezone(timedelta(hours=5, minutes=30))
MARKET_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
MARKET_SOURCE = "https://www.data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi"
COMMODITIES = {"onion": "Onion", "tomato": "Tomato", "soybean": "Soyabean",
               "cotton": "Cotton", "sugarcane": "Sugarcane"}


async def market_prices(http, api_key: str, args: MarketArgs) -> MarketPrices:
    if not api_key:
        raise ToolFailure("missing_market_key")
    if not (args.market or args.district):
        raise ToolFailure("invalid_tool")
    fields = args.model_dump(exclude_none=True)
    fields["commodity"] = COMMODITIES.get(args.commodity.casefold(), args.commodity)
    params = {"api-key": api_key, "format": "json", "limit": 100,
              **{f"filters[{key}]": value for key, value in fields.items()}}
    data = await get_json(http, MARKET_URL, "api.data.gov.in", params)
    if not isinstance(data.get("records"), list):
        raise ToolFailure("unavailable")
    prices = []
    for row in data["records"][:100]:
        # Validate and re-check returned geography and commodity. The official API can omit filters.
        if not isinstance(row, dict) or any(normalize(str(row.get(key, ""))) != normalize(value)
                                            for key, value in fields.items()):
            continue
        try:
            price = PriceRecord.model_validate({**row, "reported_date": row.get("arrival_date"),
                                                "unit": row.get("unit") or "INR/quintal"})
        except (ValidationError, ValueError):
            continue
        if price.min_price <= price.modal_price <= price.max_price and price.reported_date <= datetime.now(IST).date():
            prices.append(price)
    regions = {(row.state.casefold(), row.district.casefold(), row.market.casefold()) for row in prices}
    return MarketPrices(records=sorted(prices, key=lambda price: price.reported_date, reverse=True)[:3],
                        ambiguous=len(regions) > 1)
