from collections import OrderedDict, deque
from copy import deepcopy
from dataclasses import dataclass, field
from threading import Lock
from time import monotonic

from .offline.intent_engine import CROP_ALIASES, FOLLOW_UP, explicit_forecast, identified, is_greeting, live_intent, matches, normalize
from .offline.knowledge_service import Entry, KnowledgeRetriever
from .safety import SAFE_REPLY, unsafe_request
from .api.models import ChatRequest, ChatResponse, Intent, Language, Source

WEATHER = Source(label="IMD · District forecasts", url="https://mausam.imd.gov.in/responsive/agromet_adv_ser_district_level_wx_forecast.php")
MARKETS = Source(label="AGMARKNET · Daily mandi prices", url="https://data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi")

# Each tuple uses Marathi, Hindi and English in that order.
LANG_INDEX = {"mr": 0, "hi": 1, "en": 2}
CROP_NAMES = {
    "tomato": ("टोमॅटो", "टमाटर", "tomato"),
    "onion": ("कांदा", "प्याज", "onion"),
    "soybean": ("सोयाबीन", "सोयाबीन", "soybean"),
    "cotton": ("कापूस", "कपास", "cotton"),
    "sugarcane": ("ऊस", "गन्ना", "sugarcane"),
    "wheat": ("गहू", "गेहूं", "wheat"),
    "rice": ("भात", "धान", "rice"),
    "maize": ("मका", "मक्का", "maize"),
    "chickpea": ("हरभरा", "चना", "chickpea"),
    "mustard": ("मोहरी", "सरसों", "mustard"),
    "potato": ("बटाटा", "आलू", "potato"),
}
MESSAGES = {
    "crop": (
        "कोणत्या पिकाबद्दल विचारत आहात? उदा. गहू, भात, टोमॅटो, कांदा, सोयाबीन, हरभरा, कापूस किंवा ऊस?",
        "आप किस फसल की बात कर रहे हैं? जैसे गेहूं, धान, टमाटर, प्याज, सोयाबीन, चना, कपास या गन्ना?",
        "Which crop is it? For example wheat, rice, tomato, onion, soybean, chickpea, cotton or sugarcane?",
    ),
    "symptom": (
        "{crop} पिकात काय दिसत आहे? पाने पिवळी पडत आहेत, डाग आहेत, की झाड कोमेजत आहे?",
        "{crop} की फसल में क्या दिख रहा है? पत्ते पीले हैं, धब्बे हैं या पौधा मुरझा रहा है?",
        "What do you see on your {crop} plants? Yellow leaves, spots, wilting or something else?",
    ),
    "choose_crop": (
        "एका वेळी एक पीक निवडा. कोणत्या पिकापासून सुरू करू?",
        "एक बार में एक फसल चुनें। किस फसल से शुरू करें?",
        "Let's look at one crop at a time. Which crop should we start with?",
    ),
    "unknown": (
        "मी शेतीच्या प्रश्नांत मदत करू शकतो. पिकाचे नाव आणि शेतात दिसणारी समस्या सांगा, किंवा पाणी अथवा खताबद्दल विचारा.",
        "मैं खेती के सवालों में मदद कर सकता हूँ। फसल का नाम और दिख रही समस्या बताएँ, या सिंचाई और खाद के बारे में पूछें।",
        "I can help with farming questions. Tell me the crop and what you see in the field, or ask about irrigation or fertilizer.",
    ),
    "weather": (
        "या प्रात्यक्षिकात थेट हवामान उपलब्ध नाही. तुमच्या जिल्ह्याचा ताजा अंदाज भारतीय हवामान विभागाच्या जिल्हानिहाय पानावर पाहा.",
        "इस प्रोटोटाइप में लाइव मौसम उपलब्ध नहीं है। अपने जिले का ताजा पूर्वानुमान भारतीय मौसम विभाग के जिला पेज पर देखें।",
        "Live weather is unavailable in this prototype. Check the IMD district page for your latest local forecast.",
    ),
    "weather_location": ("तुमचा जिल्हा कोणता?", "आपका जिला कौन सा है?", "Which district are you in?"),
    "market_prices": (
        "या प्रात्यक्षिकात थेट बाजारभाव उपलब्ध नाहीत. आजचा दर Agmarknet वर किंवा स्थानिक बाजार समितीकडे तपासा.",
        "इस प्रोटोटाइप में लाइव मंडी भाव उपलब्ध नहीं हैं। आज का भाव Agmarknet या स्थानीय मंडी समिति से पता करें।",
        "Live market prices are unavailable in this prototype. Check today's price on AGMARKNET or with your local market committee.",
    ),
    "market_prices_location": ("कोणत्या बाजाराचा दर हवा आहे?", "किस मंडी का भाव चाहिए?", "Which market are you checking?"),
    "context": (
        "{crop} पिकासाठी पुढील तपासणी करा.",
        "{crop} की फसल में ये जाँच करें।",
        "For your {crop} plants, start with these checks.",
    ),
}
DISEASE_TERMS = ("रोग*", "पान*", "bimar*", "बीमारी*", "पत्त*", "disease*", "leaf", "leaves", "sick")
LOCATION_TERMS = ("जिल्ह*", "जिले*", "जिला*", "district", "market", "mandi", "मंडी", "बाजार", "नाशिक", "नासिक", "पुणे", "नागपूर", "nashik", "pune", "nagpur")
LOCATION_QUESTION_WORDS = ("what", "how", "why", "who", "काय", "कसे", "का", "क्या", "कैसे", "क्यों")


def localized(key: str, language: Language, **values: str) -> str:
    return MESSAGES[key][LANG_INDEX[language]].format(**values)


@dataclass
class Session:
    language: Language
    crop: str | None = None
    intent: Intent = "unknown"
    symptoms: set[str] = field(default_factory=set)
    pending: str | None = None
    entry_id: str | None = None
    pending_query: list[str] = field(default_factory=list)
    history: deque[tuple[str, str]] = field(default_factory=lambda: deque(maxlen=8))
    updated_at: float = field(default_factory=monotonic)


class ConversationEngine:
    def __init__(self, knowledge: KnowledgeRetriever, *, ttl_seconds=1800, max_sessions=512, offline_live_fallback=True):
        self.knowledge = knowledge
        self.ttl_seconds = ttl_seconds
        self.max_sessions = max_sessions
        self.offline_live_fallback = offline_live_fallback
        self.sessions: OrderedDict[str, Session] = OrderedDict()
        self.in_flight: dict[str, object] = {}
        self.lock = Lock()

    def reset(self, session_id: str) -> None:
        with self.lock:
            self.sessions.pop(session_id, None)
            self.in_flight.pop(session_id, None)

    def chat(self, request: ChatRequest, transform=None, cancelled=None) -> ChatResponse:
        session_id = request.session_id
        operation = object()
        with self.lock:
            now = monotonic()
            while self.sessions and next(iter(self.sessions.values())).updated_at <= now - self.ttl_seconds:
                self.sessions.popitem(last=False)
            previous = self.sessions.get(session_id)
            state = deepcopy(previous) if previous else Session(request.language)
            self.in_flight[session_id] = operation
        state.language = request.language
        try:
            result = self._reply(request, state)
            if transform:
                result = transform(request, result)
            # Store short context signals and assistant replies without retaining raw transcripts.
            state.history.append((result.intent, result.answer))
        except Exception:
            with self.lock:
                if self.in_flight.get(session_id) is operation:
                    self.in_flight.pop(session_id)
            raise
        with self.lock:
            if self.in_flight.get(session_id) is operation:
                self.in_flight.pop(session_id)
                if cancelled is None or not cancelled():
                    state.updated_at = monotonic()
                    self.sessions[session_id] = state
                    self.sessions.move_to_end(session_id)
                    if len(self.sessions) > self.max_sessions:
                        self.sessions.popitem(last=False)
        return result

    def _reply(self, request: ChatRequest, state: Session) -> ChatResponse:
        language = request.language
        tokens = normalize(request.message)

        def reply(intent: Intent, answer: str, *, clarify=False, source=None, entry=None, context=False) -> ChatResponse:
            return ChatResponse(session_id=request.session_id, language=language, crop=state.crop,
                                intent=intent, answer=answer, needs_clarification=clarify,
                                sources=[source] if source else [], knowledge_id=entry.id if entry else None,
                                context_used=context)

        if unsafe_request(tokens):
            return reply("unsafe", SAFE_REPLY[language])
        if is_greeting(tokens):
            answer = (
                "नमस्कार! आपण कोणता प्रश्न विचारू इच्छिता?",
                "नमस्ते! आप क्या पूछना चाहते हैं?",
                "Namaskar! How may I assist you today?",
            )[LANG_INDEX[language]]
            return reply("general", answer).model_copy(update={"response_provider": "conversation", "crop": None})

        crops = identified(tokens, CROP_ALIASES)
        if len(crops) > 1:
            return reply("unknown", localized("choose_crop", language), clarify=True)

        live = live_intent(tokens) if self.offline_live_fallback else None
        if live == "weather" and not explicit_forecast(tokens):
            crop = crops[0] if crops else state.crop
            if self.knowledge.retrieve(tokens, language, crop):
                live = None
        if live:
            state.intent = live
            state.pending = live
            state.pending_query.clear()
            source = WEATHER if live == "weather" else MARKETS
            location = localized(f"{live}_location", language)
            return reply(live, f"{location} {localized(live, language)}", clarify=True, source=source)

        if state.pending in {"weather", "market_prices"} and tokens and not crops:
            topic = state.pending
            candidate = request.message.strip().rstrip(".।")
            is_location = any(matches(tokens, term) for term in LOCATION_TERMS)
            is_short_answer = len(tokens) <= 3 and all(token.isalpha() or not token.isascii() for token in tokens)
            is_question = "?" in candidate or any(matches(tokens, term) for term in LOCATION_QUESTION_WORDS)
            if is_location or (is_short_answer and not is_question and not self.knowledge.retrieve(tokens, language, None)):
                state.pending = None
                source = WEATHER if topic == "weather" else MARKETS
                return reply(topic, localized(topic, language), source=source)

        if crops and crops[0] != state.crop:
            if state.pending != "crop":
                state.pending = None
                state.entry_id = None
                state.pending_query.clear()
            state.crop = crops[0]
            state.symptoms.clear()

        clues = set(identified(tokens, FOLLOW_UP))
        if state.pending == "symptom_detail" and state.entry_id and clues and len(tokens) <= 16:
            entry = self.knowledge.get(state.entry_id)
            relevant = {"wet_soil", "dry_soil", "morning", "yes", "no"} if entry.id == "wilting" else {
                "old_leaves", "new_leaves", "pest_observed", "pest_absent", "yes", "no"
            }
            if clues & relevant:
                state.symptoms.update(clues & relevant)
                state.pending = None
                crop_name = CROP_NAMES[state.crop][LANG_INDEX[language]]
                answer = f"{localized('context', language, crop=crop_name)} {entry.actions[language]} {entry.escalation[language]}"
                return reply(entry.intent, answer, source=entry.source, entry=entry, context=True)

        if crops and state.pending == "crop":
            tokens = [*tokens, *state.pending_query]
            state.pending_query.clear()

        entry = self.knowledge.retrieve(tokens, language, state.crop)
        if entry:
            state.intent = entry.intent
            state.entry_id = entry.id
            if entry.clarification and not state.crop:
                state.pending = "crop"
                state.pending_query = tokens
                return reply(entry.intent, localized("crop", language), clarify=True, entry=entry)

            state.symptoms.update(entry.symptoms)
            state.pending = None
            if entry.clarification:
                state.pending = "symptom_detail"
                return reply(entry.intent, entry.clarification[language], clarify=True, entry=entry)
            return reply(entry.intent, entry.actions[language], source=entry.source, entry=entry)

        if crops or any(matches(tokens, term) for term in DISEASE_TERMS):
            state.intent = "crop_disease"
            if state.crop:
                state.pending = "symptom"
                crop_name = CROP_NAMES[state.crop][LANG_INDEX[language]]
                return reply(state.intent, localized("symptom", language, crop=crop_name), clarify=True)
            state.pending = "crop"
            state.pending_query = tokens
            return reply(state.intent, localized("crop", language), clarify=True)

        return reply("unknown", localized("unknown", language))
