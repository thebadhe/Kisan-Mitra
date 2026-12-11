import asyncio
import re
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from time import monotonic

from pydantic import ValidationError

from ..config import AIError
from ..conversation import CROP_NAMES, LANG_INDEX, WEATHER as IMD
from ..offline.intent_engine import (CROP_ALIASES, FOLLOW_UP, WEATHER_MEASUREMENTS, agriculture_related, external_intent,
                             identified, is_greeting, live_intent, matches, normalize, weather_measurement)
from .geocoding import GEOCODING_SOURCE
from .government_schemes import SCHEME_LINKS
from .market_prices import COMMODITIES, IST, MARKET_SOURCE
from .weather import WEATHER_SOURCE
from .web_search import AGRICULTURE_LINKS
from .models import Place, SearchArgs, ToolRequest
from .reference import reference_topic
from ..safety import unsafe_request
from ..api.models import ChatResponse, ExternalData, Source
from .registry import ToolFailure

METEO = Source(label="Open-Meteo · Forecast", url=WEATHER_SOURCE)
GEO = Source(label="Open-Meteo · Geocoding", url=GEOCODING_SOURCE)
MARKET = Source(label="AGMARKNET · Official mandi reports", url=MARKET_SOURCE)
PLACES = {
    "Pune": (("पुणे", "पुण्यात", "पुण्या", "पुण्याचा", "पुण्याचे", "पुण्याला", "pune", "poona"), "Pune"),
    "Nashik": (("नाशिक", "नाशिकमध्ये", "नाशिकमधे", "नाशिकला", "नासिक", "nashik", "nasik"), "Nashik"),
    "Lasalgaon": (("लासलगाव", "लासलगांव", "लासलगावात", "lasalgaon"), "Nashik"),
    "Nagpur": (("नागपूर", "नागपुर", "नागपुरात", "nagpur"), "Nagpur"),
    "Solapur": (("सोलापूर", "सोलापुरात", "solapur"), "Solapur"),
    "Sangli": (("सांगली", "सांगलीत", "sangli"), "Sangli"),
    "Satara": (("सातारा", "साताऱ्यात", "satara"), "Satara"),
}
ORDINALS = {"1": 0, "१": 0, "पहिला": 0, "पहली": 0, "पहले": 0, "first": 0,
            "2": 1, "२": 1, "दुसरा": 1, "दूसरा": 1, "second": 1,
            "3": 2, "३": 2, "तिसरा": 2, "तीसरा": 2, "third": 2}
LOCATION_STOP = {"today", "tomorrow", "now", "please", "forecast", "weather", "rain", "will",
                 "what", "how", "is", "the", "current", "right", "tell", "me", "in", "near", "for", "of",
                 "aj", "aaj", "udya", "kal", "kase", "kasa", "kay", "kitna", "kiti", "aahe", "ahe", "hai",
                 "आज", "उद्या", "कल", "बारिश", "पाऊस", "हवामान", "होईल", "पडेल", "क्या", "का",
                 "किती", "कितना", "काय", "आहे", "है", "कैसा", "सध्या", "अभी", "में", "मौसम"}
LOCATION_POSSESSIVE = {"che", "cha", "chi", "chya", "चे", "चा", "ची", "च्या", "का", "के", "की"}
DELHI_ALIASES = ("दिल्ली", "दिल्लीचे", "दिल्लीत", "दिल्लीच्या")
SUFFIXES = ("मध्ये", "मधे", "जिल्ह्यातील", "जिल्ह्यात", "गावात")
SEARCH_TOOLS = ("search_agricultural_sources", "search_government_schemes", "search_knowledge_base")

COPY = {
    "place": ("तुमचे गाव किंवा जिल्हा सांगा.", "अपना गाँव या ज़िला बताइए।", "What is your village or district?"),
    "no_place": ("हे ठिकाण सापडले नाही. गावासोबत जिल्ह्याचे नाव सांगा.",
                 "यह जगह नहीं मिली। गाँव के साथ ज़िले का नाम बताइए।",
                 "I couldn’t find that place. Include the district with the village name."),
    "which_place": ("एकापेक्षा जास्त ठिकाणे सापडली. योग्य क्रमांक सांगा. {choices}",
                    "एक से अधिक जगहें मिलीं। सही नंबर बताइए। {choices}",
                    "I found several matches. Choose the matching number. {choices}"),
    "weather_failed": ("आत्ता हवामानाचा अंदाज मिळाला नाही. भारतीय हवामान विभागाचा दुवा पाहा.",
                       "अभी मौसम का पूर्वानुमान नहीं मिला। भारतीय मौसम विभाग का लिंक देखें।",
                       "I couldn’t retrieve the forecast. Check the India Meteorological Department link."),
    "current": ("{place} येथे सध्या तापमान {temp}, आर्द्रता {humidity}, पाऊस {precip}.",
                "{place} में अभी तापमान {temp}, नमी {humidity}, बारिश {precip}।",
                "In {place}, current temperature is {temp}, humidity is {humidity}, and precipitation is {precip}."),
    "celsius": (" अंश सेल्सिअस", " डिग्री सेल्सियस", "°C"),
    "millimeters": (" मिमी", " मिमी", " mm"),
    "day": ("{day} रोजी {low} ते {high} अंश आणि पावसाची शक्यता {rain}.",
            "{day} को {low} से {high} डिग्री और बारिश की संभावना {rain}।",
            "On {day}, {low} to {high}°C with {rain} chance of rain."),
    "missing_weather_value": ("उपलब्ध नाही", "उपलब्ध नहीं", "unavailable"),
    "commodity": ("कोणत्या पिकाचा भाव हवा?", "किस फसल का भाव चाहिए?", "Which crop price are you checking?"),
    "market_place": ("बाजाराचे नाव सांगा. वेगळे ठिकाण असल्यास बाजार, जिल्हा आणि राज्य स्वल्पविरामाने लिहा.",
                     "मंडी का नाम बताइए। नई जगह के लिए मंडी, ज़िला और राज्य अल्पविराम से लिखें।",
                     "Which mandi? For other places, enter market, district, and state separated by commas."),
    "market_failed": ("आत्ता अधिकृत बाजारभाव मिळाला नाही. एगमार्कनेटचा दुवा पाहा किंवा बाजार समितीला विचारा.",
                      "अभी आधिकारिक मंडी भाव नहीं मिला। एगमार्कनेट का लिंक देखें या मंडी समिति से पूछें।",
                      "I couldn’t retrieve an official price. Check AGMARKNET or contact the local market committee."),
    "price": ("{market} येथे {commodity} साठी {day} रोजी नोंदवलेला दर. किमान {low}, कमाल {high}, सर्वसाधारण {modal} {unit}.",
              "{market} में {commodity} का {day} को दर्ज भाव। न्यूनतम {low}, अधिकतम {high}, प्रचलित {modal} {unit}।",
              "The reported {commodity} price at {market} on {day} was {low} minimum, {high} maximum and {modal} modal {unit}."),
    "quintal": ("रुपये प्रति क्विंटल", "रुपये प्रति क्विंटल", "rupees per quintal"),
    "old_price": ("ही जुनी नोंद आहे.", "यह पुरानी रिपोर्ट है।", "This is an older report."),
    "schemes": ("शेतकऱ्यांच्या योजनांसाठी खालील अधिकृत पाने पाहा. पात्रता आणि अर्जाची तारीख तिथे तपासा.",
                "किसान योजनाओं के लिए नीचे दिए आधिकारिक पेज देखें। पात्रता और आवेदन की तारीख वहीं जाँचें।",
                "Check these official pages for farmer schemes, eligibility, and application dates."),
    "scheme_examples": ("तपासलेल्या पानांवर {names} यांची माहिती आहे.",
                        "जाँचे गए पेजों पर {names} की जानकारी है।", "Verified pages include {names}."),
    "agriculture": ("अधिक माहितीसाठी खालील अधिकृत कृषी स्रोत पाहा.",
                    "अधिक जानकारी के लिए नीचे दिए आधिकारिक कृषि स्रोत देखें।",
                    "Check the official agricultural sources below for more information."),
    "unverified_search": ("आत्ता स्रोताची पडताळणी करता आली नाही. अधिकृत दुवे खाली दिले आहेत.",
                          "अभी स्रोत की पुष्टि नहीं हो सकी। आधिकारिक लिंक नीचे हैं।",
                          "I couldn’t verify the source pages right now. The official reference links are below."),
}


def phrase(key, language, **values):
    return COPY[key][LANG_INDEX[language]].format(**values)


def normalize_place(text: str) -> str:
    # Preserve the comma accepted by Open-Meteo for a state qualifier.
    return ", ".join(part for part in (" ".join(normalize(value)) for value in text.split(",")) if part)[:100]


def place_name(text, tokens, *, bare=False):
    def is_modifier(token):
        return token in LOCATION_STOP or token in LOCATION_POSSESSIVE or any(
            matches([token], term) for term in WEATHER_MEASUREMENTS
        )

    if any(alias in tokens for alias in DELHI_ALIASES):
        return "Delhi"
    for name, (aliases, _) in PLACES.items():
        if any(alias in tokens for alias in aliases):
            if bare and "," in text:
                qualifier = normalize_place(text.split(",", 1)[-1])
                if qualifier and "," not in qualifier:
                    return f"{name}, {qualifier}"[:100]
            return name
    match = re.search(r"\b(?:in|near|for)\s+([^?।]+)", text, re.I)
    if match:
        words = []
        for token in normalize(match.group(1)):
            if is_modifier(token):
                break
            words.append(token)
        return " ".join(words)[:100] or None
    for index, token in enumerate(tokens):
        if token in {"में", "जवळ", "जिले", "जिल्हा"} and index and tokens[index - 1] not in LOCATION_STOP:
            return tokens[index - 1]
        for suffix in SUFFIXES:
            if token.endswith(suffix) and len(token) > len(suffix) + 1:
                return token.removesuffix(suffix)
    if weather_measurement(tokens):
        metric = next(i for i, token in enumerate(tokens)
                      if any(matches([token], term) for term in WEATHER_MEASUREMENTS))
        # In mixed-language requests the place often precedes a connector such as “che”.
        for words, backwards in ((tokens[:metric][::-1], True), (tokens[metric + 1:], False)):
            side = []
            for token in words:
                if is_modifier(token):
                    if side:
                        break
                    continue
                side.append(token)
            if side:
                if backwards:
                    for suffix in ("च्या", "चे", "चा", "ची"):
                        if side[0].endswith(suffix) and len(side[0]) > len(suffix) + 1:
                            side[0] = side[0].removesuffix(suffix)
                            break
                return " ".join(reversed(side) if backwards else side)[:100]
    if bare and 1 <= len(tokens) <= 6:
        return normalize_place(text) or None
    return None


@dataclass
class Context:
    place: Place | None = None
    pending: str | None = None
    alternatives: list[Place] = field(default_factory=list)
    commodity: str | None = None
    market: tuple[str, str | None, str | None] | None = None
    tomorrow: bool = False
    updated_at: float = field(default_factory=monotonic)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class LiveChat:
    def __init__(self, data):
        self.data = data
        self.registry = data.registry
        self.sessions: OrderedDict[str, Context] = OrderedDict()

    def reset(self, session_id):
        self.sessions.pop(session_id, None)

    def _session(self, session_id):
        now = monotonic()
        while self.sessions and (now - next(iter(self.sessions.values())).updated_at > 1800 or len(self.sessions) >= 512):
            self.sessions.popitem(last=False)
        ctx = self.sessions.setdefault(session_id, Context())
        ctx.updated_at = now
        self.sessions.move_to_end(session_id)
        return ctx

    @staticmethod
    def _reply(body, intent, answer, *, sources=(), tool=None, result=None, data_date=None,
               timezone=None, clarify=False, details=None, available=False):
        meta = ExternalData(tool=tool, freshness="cached" if available and result.cached else
                            "fresh" if available else "unavailable",
                            retrieved_at=result.retrieved_at if available else None, data_date=data_date,
                            timezone=timezone, details=details or {}) if tool else None
        return ChatResponse(session_id=body.session_id, language=body.language, intent=intent, answer=answer,
                            sources=list(sources), external_data=meta, needs_clarification=clarify,
                            response_provider="external_tools", is_demo=not available)

    async def route(self, body, *, default_location=""):
        tokens = normalize(body.message)
        if is_greeting(tokens) or unsafe_request(tokens):
            return None
        intent = external_intent(tokens)
        if intent is None and live_intent(tokens) == "weather":
            crops = identified(tokens, CROP_ALIASES)
            if not self.data.knowledge.retrieve(tokens, body.language, crops[0] if len(crops) == 1 else None):
                intent = "weather"
        if intent is None and self.data.search_enabled and not agriculture_related(tokens):
            topic = reference_topic(tokens)
            if topic:
                try:
                    used = await self.registry.call({"name": "lookup_reference", "arguments": {
                        "query": topic, "language": body.language,
                    }})
                    if used.value.source:
                        return self._reply(body, "general", used.value.excerpt, sources=[used.value.source],
                                           tool="lookup_reference", result=used, available=True)
                except ToolFailure:
                    pass
                return None
        ctx = self.sessions.get(body.session_id)
        if not intent and (not ctx or not ctx.pending or monotonic() - ctx.updated_at > 1800):
            return None
        ctx = self._session(body.session_id)
        async with ctx.lock:
            if not intent:
                crops = identified(tokens, CROP_ALIASES)
                crop_detail = (identified(tokens, FOLLOW_UP) and
                               any(matches(tokens, term) for term in
                                   ("पान*", "पत्त*", "leaf", "leaves", "कीड*", "कीड़*", "soil", "माती", "मिट्टी")))
                follow_up = (len(tokens) <= 6 and "?" not in body.message and
                             (not tokens or tokens[0] not in {"what", "how", "why", "tell", "define", "explain"}) and
                             not crop_detail and
                             (not agriculture_related(tokens) or ctx.pending == "market_prices" and crops and len(tokens) <= 3))
                if not follow_up:
                    ctx.pending = None
                    ctx.alternatives.clear()
                    return None
            if intent == "government_schemes":
                ctx.pending = None
                return await self._search_reply(body, "search_government_schemes")
            if (intent or ctx.pending) == "weather":
                return await self._weather(body, ctx, tokens, bool(intent), default_location)
            return await self._market(body, ctx, tokens, bool(intent))

    async def _weather(self, body, ctx, tokens, new_question, default_location=""):
        lang = body.language
        if new_question:
            ctx.tomorrow = any(word in tokens for word in ("उद्या", "udya", "tomorrow")) or (
                "कल" in tokens and any(word in tokens for word in ("होगी", "होगा", "रहेगा"))
            )
            ctx.alternatives.clear()
        ctx.pending = "weather"
        try:
            if ctx.alternatives and not new_question and tokens and tokens[0] in ORDINALS:
                number = ORDINALS[tokens[0]]
                if number >= len(ctx.alternatives):
                    return self._ambiguity(body, ctx)
                ctx.place = ctx.alternatives[number]
                ctx.alternatives.clear()
                name = None
            else:
                name = place_name(body.message, tokens, bare=not new_question)
                if not name and new_question and not ctx.place:
                    name = default_location
            if name:
                ctx.place = None
                result = await self.registry.call({"name": "geocode_location", "arguments": {"location": name}})
                places = result.value.places
                target = normalize(name.split(",")[0])
                exact = [item for item in places if normalize(item.name) == target]
                administrative = any(word in tokens for word in ("district", "जिल्हा", "ज़िला", "जिला", "जिल्ह्यात"))
                if administrative:
                    districts = [item for item in places if item.feature_code in {"ADM2", "ADM3"}
                                 and (normalize(item.name) == target or normalize(item.admin2 or "") == target
                                      or normalize(item.name)[:len(target)] == target)]
                    if districts:
                        exact = districts
                matches = exact or places
                unique = list({(item.label, item.feature_code): item for item in matches}.values())
                capitals = [item for item in unique if item.feature_code in {"PPLC", "PPLA"}]
                if exact and not administrative and "," not in name and len(capitals) == 1:
                    unique = capitals
                if not unique:
                    ctx.alternatives.clear()
                    return self._reply(body, "weather", phrase("no_place", lang), sources=[GEO],
                                       tool="geocode_location", clarify=True)
                if len(unique) > 1 or not exact:
                    ctx.alternatives = unique[:3]
                    return self._ambiguity(body, ctx, result)
                ctx.place = unique[0]
                ctx.alternatives.clear()
            if not ctx.place:
                return self._reply(body, "weather", phrase("place", lang), clarify=True)
            used = await self.registry.call({"name": "get_weather", "arguments": {
                "latitude": ctx.place.latitude, "longitude": ctx.place.longitude, "forecast_days": 3,
            }})
        except ToolFailure:
            ctx.pending = None
            return self._reply(body, "weather", phrase("weather_failed", lang), sources=[METEO, IMD], tool="get_weather")
        ctx.pending = None
        weather = used.value
        now = weather.current

        def metric(number, suffix=""):
            if number is None:
                return phrase("missing_weather_value", lang)
            return f"{str(number).removesuffix('.0')}{suffix}"

        text = [phrase("current", lang, place=ctx.place.label, temp=metric(now.temperature_2m, phrase("celsius", lang)),
                       humidity=metric(now.relative_humidity_2m, "%"),
                       precip=metric(now.precipitation, phrase("millimeters", lang)))]
        days = weather.forecast
        if ctx.tomorrow:
            requested = datetime.now(IST).date() + timedelta(days=1)
            days = sorted(days, key=lambda day: day.date != requested)
        for day in days:
            text.append(phrase("day", lang, day=day.date.isoformat(), low=metric(day.minimum),
                               high=metric(day.maximum), rain=metric(day.rain_probability, "%")))
        return self._reply(body, "weather", " ".join(text), sources=[METEO], tool="get_weather",
                           result=used, available=True, data_date=now.time.date(), timezone=weather.timezone,
                           details={"location": ctx.place.label, **weather.model_dump(mode="json")})

    def _ambiguity(self, body, ctx, result=None):
        labels = [place.label for place in ctx.alternatives]
        choices = " ".join(f"{i}. {label}." for i, label in enumerate(labels, 1))
        return self._reply(body, "weather", phrase("which_place", body.language, choices=choices),
                           sources=[GEO], tool="geocode_location" if result else None, result=result,
                           available=bool(result), clarify=True, details={"choices": labels})

    async def _market(self, body, ctx, tokens, new_question):
        lang = body.language
        crops = identified(tokens, CROP_ALIASES)
        if len(crops) == 1:
            ctx.commodity = crops[0]
        if not self.data.market_key:
            ctx.pending = None
            return self._reply(body, "market_prices", phrase("market_failed", lang), sources=[MARKET],
                               tool="get_market_price")
        ctx.pending = "market_prices"
        place = place_name(body.message, tokens, bare=not new_question and not crops)
        if place in PLACES:
            ctx.market = (place, PLACES[place][1], "Maharashtra")
        elif not new_question and "," in body.message:
            fields = [item.strip() for item in body.message.split(",")]
            if len(fields) == 3 and all(1 < len(item) <= 80 for item in fields):
                ctx.market = tuple(fields)
        elif place:
            ctx.market = (place, None, None)
        if not ctx.commodity or not ctx.market:
            return self._reply(body, "market_prices", phrase("commodity" if not ctx.commodity else "market_place", lang),
                               clarify=True)
        market, district, state = ctx.market
        try:
            prices = await self.registry.call({"name": "get_market_price", "arguments": {
                "commodity": COMMODITIES[ctx.commodity], "market": market, "district": district, "state": state,
            }})
            if not prices.value.records:
                raise ToolFailure("no_records")
        except ToolFailure:
            ctx.pending = None
            return self._reply(body, "market_prices", phrase("market_failed", lang), sources=[MARKET], tool="get_market_price")
        if prices.value.ambiguous:
            ctx.market = None
            return self._reply(body, "market_prices", phrase("market_place", lang), sources=[MARKET], clarify=True)
        ctx.pending = None
        row = prices.value.records[0]
        unit = phrase("quintal", lang) if row.unit == "INR/quintal" else row.unit
        text = phrase("price", lang, market=row.market, commodity=CROP_NAMES[ctx.commodity][LANG_INDEX[lang]],
                      day=row.reported_date, unit=unit, low=f"{row.min_price:f}",
                      high=f"{row.max_price:f}", modal=f"{row.modal_price:f}")
        if row.reported_date < datetime.now(IST).date():
            text += " " + phrase("old_price", lang)
        return self._reply(body, "market_prices", text, sources=[MARKET], tool="get_market_price",
                           result=prices, available=True, data_date=row.reported_date, timezone="Asia/Kolkata",
                           details=prices.value.model_dump(mode="json"))

    async def _search_reply(self, body, name):
        scheme = name == "search_government_schemes"
        intent = "government_schemes" if scheme else "agricultural_search"
        refs = None
        try:
            refs = await self.registry.call({"name": name, "arguments": {"query": body.message[:300]}})
        except ToolFailure:
            pass
        if refs:
            hits = refs.value.hits
            verified = any(hit.verified for hit in hits)
            links = [Source(label=hit.title, url=hit.url) for hit in hits]
        else:

            links = [Source(label=title, url=url) for title, url in (SCHEME_LINKS if scheme else AGRICULTURE_LINKS)]
            verified = False
        key = ("schemes" if scheme else "agriculture") if verified else "unverified_search"
        answer = phrase(key, body.language)
        if scheme and verified:
            names = []
            if any(hit.verified and hit.url.rstrip("/").endswith("/schemes/pm-kisan") for hit in hits):
                names.append(("पीएम-किसान", "पीएम-किसान", "PM-KISAN")[LANG_INDEX[body.language]])
            if any(hit.verified and hit.url.rstrip("/") == "https://pmfby.gov.in" for hit in hits):
                names.append(("प्रधानमंत्री पीक विमा योजना", "प्रधानमंत्री फसल बीमा योजना",
                              "Pradhan Mantri Fasal Bima Yojana")[LANG_INDEX[body.language]])
            if names:
                answer = phrase("scheme_examples", body.language, names=", ".join(names)) + " " + answer
        return self._reply(body, intent, answer, sources=links, tool=name, result=refs,
                           available=verified, details={"provider": refs.value.provider} if refs else None)

    async def after_local(self, body, reply, ai=None):
        tokens = normalize(body.message)
        if (reply.intent != "unknown" or not agriculture_related(tokens)
                or any(matches(tokens, term) for term in ("joke*", "विनोद*", "चुटकुल*"))):
            return reply
        scheme_hint = any(matches(tokens, term) for term in ("subsid*", "grant*", "अनुदान*", "सब्सिडी*"))
        name = "search_government_schemes" if scheme_hint else "search_agricultural_sources"
        query = body.message[:300]
        if ai and ai.generator.process and ai.generator.process.poll() is None and len(query) <= 140:
            try:
                async with ai.reserve():
                    proposal = await ai.run(ai.generator.choose_tool, query, body.language)
                valid = ToolRequest.model_validate(proposal)
                if valid.name in SEARCH_TOOLS and valid.arguments.get("query") == query:
                    if valid.name == "search_knowledge_base" and valid.arguments.get("language") == body.language:
                        local = await self.registry.call(valid)
                        if local.value.passages:
                            return reply.model_copy(update={"answer": local.value.passages[0], "sources": local.value.sources,
                                                            "needs_clarification": False, "response_provider": "knowledge_rules"})
                    elif valid.name == "search_agricultural_sources" or (valid.name == "search_government_schemes" and scheme_hint):
                        SearchArgs.model_validate(valid.arguments)
                        name = valid.name
            except (AIError, ValidationError, ToolFailure):
                pass
        return await self._search_reply(body, name)
