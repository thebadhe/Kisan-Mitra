from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from ..api.models import Language, Source, ToolName

Query = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=300)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class Arguments(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class ToolRequest(Arguments):
    name: ToolName
    arguments: dict


class SearchArgs(Arguments):
    query: Query
    max_results: int = Field(default=5, ge=1, le=5)


class LocateArgs(Arguments):
    location: Label


class WeatherArgs(Arguments):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    forecast_days: int = Field(default=3, ge=1, le=3)


class MarketArgs(Arguments):
    commodity: Label
    state: Label | None = None
    district: Label | None = None
    market: Label | None = None


class KnowledgeArgs(Arguments):
    query: Query
    language: Language


class ReferenceResult(Arguments):
    excerpt: str = ""
    source: Source | None = None


class Place(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    id: int
    name: Label
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    admin1: Label | None = None
    admin2: Label | None = None
    feature_code: str = ""
    country_code: str = "IN"

    @property
    def label(self) -> str:
        return ", ".join(dict.fromkeys(value for value in (self.name, self.admin2, self.admin1) if value))


class Locations(BaseModel):
    places: list[Place] = Field(max_length=8)


class CurrentWeather(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    time: datetime
    temperature_2m: float | None
    relative_humidity_2m: float | None = Field(ge=0, le=100)
    precipitation: float | None = Field(ge=0)


class ForecastDay(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    date: date
    maximum: float | None
    minimum: float | None
    rain_probability: float | None = Field(ge=0, le=100)


class Weather(BaseModel):
    timezone: str
    current: CurrentWeather
    forecast: list[ForecastDay] = Field(min_length=1, max_length=3)


class PriceRecord(BaseModel):
    commodity: Label
    market: Label
    district: Label
    state: Label
    min_price: Decimal = Field(ge=0, le=1_000_000)
    max_price: Decimal = Field(ge=0, le=1_000_000)
    modal_price: Decimal = Field(ge=0, le=1_000_000)
    reported_date: date
    unit: Label = "INR/quintal"
    variety: Label | None = None

    @field_validator("reported_date", mode="before")
    @classmethod
    def indian_date(cls, value):
        if isinstance(value, str) and "/" in value:
            return datetime.strptime(value, "%d/%m/%Y").date()
        return value


class MarketPrices(BaseModel):
    records: list[PriceRecord] = Field(max_length=3)
    ambiguous: bool = False


class SearchHit(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    url: Annotated[str, StringConstraints(max_length=900)]
    verified: bool = False


class SearchResults(BaseModel):
    hits: list[SearchHit] = Field(max_length=5)
    provider: str = "DDGS"


class KnowledgeResults(BaseModel):
    passages: list[str] = Field(default_factory=list, max_length=3)
    sources: list[Source] = Field(default_factory=list, max_length=3)
