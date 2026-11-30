from functools import partial

from .geocoding import GEOCODING_SOURCE, geocode
from .government_schemes import government_schemes
from .knowledge_search import search_knowledge
from .market_prices import MARKET_SOURCE, market_prices
from .models import (KnowledgeArgs, KnowledgeResults, LocateArgs, Locations, MarketArgs,
                     MarketPrices, ReferenceResult, SearchArgs, SearchResults, Weather, WeatherArgs)
from .public_http import PublicHTTP
from .reference import lookup_reference
from .registry import Tool, ToolRegistry
from .weather import WEATHER_SOURCE, forecast
from .web_search import WebSearch, verified_hits


class LiveData:
    def __init__(self, knowledge, ai=None, *, market_key="", search_enabled=True, http=None):
        self.http = http or PublicHTTP()
        self.knowledge = knowledge
        self.market_key = market_key
        self.search_enabled = search_enabled
        search = WebSearch(self.http, search_enabled)
        self.registry = ToolRegistry([
            Tool("geocode_location", "Find a named place in India", LocateArgs, Locations, 5,
                 GEOCODING_SOURCE, partial(geocode, self.http), 3600, lambda result: bool(result.places)),
            Tool("get_weather", "Get current conditions and up to three daily forecasts", WeatherArgs, Weather, 6,
                 WEATHER_SOURCE, partial(forecast, self.http), 600),
            Tool("get_market_price", "Read dated official mandi reports", MarketArgs, MarketPrices, 6,
                 MARKET_SOURCE, self.market, 900, lambda result: bool(result.records)),
            Tool("search_web", "Find up to five official agricultural links using DDGS", SearchArgs, SearchResults, 6,
                 "https://github.com/deedy5/ddgs", search.search, 900, lambda result: bool(result.hits)),
            Tool("search_government_schemes", "Verify official scheme search results", SearchArgs, SearchResults, 10,
                 "https://www.myscheme.gov.in/", partial(government_schemes, search), 900, verified_hits),
            Tool("search_agricultural_sources", "Verify relevant official agricultural resources", SearchArgs, SearchResults, 10,
                 "https://icar.gov.in/", search.agriculture, 900, verified_hits),
            Tool("search_knowledge_base", "Search local agricultural guidance", KnowledgeArgs, KnowledgeResults, 5,
                 "Local agricultural knowledge base", partial(search_knowledge, knowledge, ai)),
            Tool("lookup_reference", "Look up a topic in a language-matched encyclopedia", KnowledgeArgs, ReferenceResult,
                 5, "https://www.wikipedia.org/", partial(lookup_reference, self.http), 900, lambda result: bool(result.source)),
        ])

    async def market(self, args: MarketArgs) -> MarketPrices:
        return await market_prices(self.http, self.market_key, args)

    async def close(self):
        await self.registry.close()
        await self.http.close()
