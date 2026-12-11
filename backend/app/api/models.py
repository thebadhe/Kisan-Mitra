from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Language = Literal["mr", "hi", "en"]
Intent = Literal["crop_disease", "irrigation", "fertilizer", "farming_practices",
                 "weather", "market_prices", "government_schemes", "agricultural_search", "unsafe", "unknown", "general"]
ToolName = Literal["search_web", "geocode_location", "get_weather", "get_market_price",
                   "search_government_schemes", "search_agricultural_sources", "search_knowledge_base", "lookup_reference"]
SessionID = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,96}$")]
Message = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]

LANGUAGES = {
    "mr": {"label": "मराठी", "locale": "mr-IN"},
    "hi": {"label": "हिन्दी", "locale": "hi-IN"},
    "en": {"label": "English", "locale": "en-IN"},
}


class SessionRequest(BaseModel):
    session_id: SessionID


class ChatRequest(SessionRequest):
    language: Language
    message: Message


class Source(BaseModel):
    label: str
    url: str


class ExternalData(BaseModel):
    tool: ToolName
    freshness: Literal["fresh", "cached", "unavailable"]
    retrieved_at: datetime | None = None
    data_date: date | None = None
    timezone: str | None = None
    details: dict = Field(default_factory=dict)


class ChatResponse(SessionRequest):
    language: Language
    intent: Intent
    crop: str | None = None
    answer: str
    needs_clarification: bool = False
    sources: list[Source] = Field(default_factory=list)
    is_demo: bool = True
    knowledge_id: str | None = None
    context_used: bool = False
    response_provider: Literal["knowledge_rules", "qwen_grounded", "qwen_general", "insufficient_evidence",
                               "external_tools", "conversation", "groq_advisor"] = "knowledge_rules"
    external_data: ExternalData | None = None
