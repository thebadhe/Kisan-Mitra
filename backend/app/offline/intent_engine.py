import unicodedata

CROP_ALIASES = {
    "tomato": ("tomato*", "tamatar*", "tometo*", "tomatocha", "टोमॅटो*", "टोमाटो*", "टमाटर*", "टमाटो*"),
    "onion": ("onion*", "kanda", "kandy*", "pyaz", "pyaaz", "कांद*", "प्याज*", "प्याज़*"),
    "soybean": ("soybean*", "soya bean*", "soyabean*", "soya*", "सोयाबीन*"),
    "cotton": ("cotton", "kapus", "kapas", "कापूस", "कापस*", "कपास*"),
    "sugarcane": ("sugarcane", "sugar cane", "oos", "ganna", "ऊस*", "उसाच*", "गन्न*", "ईख"),
    "wheat": ("wheat*", "gahu*", "gahv*", "gehu*", "gehoon*", "गहू*", "गव्ह*", "गव्हा*", "गेहूं*", "गेहूँ*"),
    "rice": ("rice*", "paddy*", "bhat*", "dhan*", "chawal*", "भात*", "धान*", "चावल*"),
    "maize": ("maize*", "corn*", "maka*", "makka*", "मका*", "मक्या*", "मक्क*"),
    "chickpea": ("chickpea*", "chana*", "harbhara*", "gram", "हरभर*", "हरभऱ्या*", "चन*", "चना*"),
    "mustard": ("mustard*", "mohari*", "sarson*", "मोहरी*", "सरसों*", "राई"),
    "potato": ("potato*", "batata*", "aloo*", "alu", "बटाट*", "बटाट्या*", "आलू*"),
}

LIVE_TERMS = {
    "weather": ("हवामान*", "पाऊस*", "पावसाचा अंदाज", "मौसम*", "बारिश*", "weather", "forecast*", "rain", "rainfall", "paus", "havaman", "mausam"),
    "market_prices": ("बाजारभाव*", "बाजार भाव*", "मंडी भाव*", "मंडी में", "मंडी का", "दर काय", "भाव*", "कीमत*", "market price*", "market rate*", "mandi price*", "price*", "mandi bhav", "bajar bhav"),
}

FORECAST_TERMS = (
    "हवामान*", "पावसाचा अंदाज", "पाऊस पडेल", "पाऊस पडणार", "पाऊस येईल", "उद्या पाऊस",
    "मौसम*", "बारिश होगी", "बारिश कब", "कल बारिश", "weather", "forecast*", "will it rain", "rain tomorrow", "rain today",
    "havaman", "mausam",
)
WEATHER_MEASUREMENTS = ("temperature", "तापमान*", "tapman", "taapman", "humidity", "आर्द्रता", "नमी", "ardrata")
WEATHER_EXPLANATIONS = ("what causes", "how does", "why does", "define", "म्हणजे काय", "कसा तयार", "कैसे बन*", "क्यों होत*")
NON_WEATHER_MEASUREMENTS = ("soil", "माती*", "मिट्टी", "body", "fever", "बुखार", "शरीर*", "compost", "storage",
                            "boil*", "oven", "water temperature", "room temperature", "what is temperature",
                            "what is humidity", "define temperature", "define humidity", "तापमान म्हणजे काय",
                            "आर्द्रता म्हणजे काय", "तापमान क्या है", "नमी क्या है")
GREETINGS = {"hi", "hello", "hey", "namaskar", "namaste", "नमस्कार", "नमस्ते", "हॅलो", "हेलो"}
LIVE_FACTS = (
    "today", "today s", "tomorrow", "latest", "current", "right now", "real time", "live score*", "news", "price*",
    "prime minister", "president of", "stock*", "exchange rate", "bitcoin", "aqi", "air quality",
    "आज", "आजचे", "आजचा", "आजची", "उद्या", "सध्या", "ताज्या", "ताजी", "ताजे", "बातम*", "भाव*", "आत्ता", "पंतप्रधान", "मुख्यमंत्री",
    "अभी", "कल", "खबर*", "ताज़*", "कीमत*", "प्रधानमंत्री", "राष्ट्रपति", "aaj", "udya", "sadhya",
)


def is_greeting(tokens: list[str]) -> bool:
    return len(tokens) == 1 and tokens[0] in GREETINGS


def requests_current_info(tokens: list[str]) -> bool:
    return any(matches(tokens, term) for term in LIVE_FACTS)


def weather_measurement(tokens: list[str]) -> bool:
    return any(matches(tokens, term) for term in WEATHER_MEASUREMENTS) and not any(
        matches(tokens, term) for term in NON_WEATHER_MEASUREMENTS
    )

SCHEME_TERMS = ("सरकारी योजन*", "शेतकरी योजन*", "कृषी योजन*", "पीक विमा", "सरकारी स्कीम*", "सरकारी योजना*",
                "किसान योजन*", "फसल बीमा", "pm kisan", "pmkisan", "pmfby", "government scheme*",
                "farm scheme*", "farmer scheme*", "crop insurance", "sarkari yojana", "सन्मान निधी", "सम्मान निधि")
AGRICULTURE_TERMS = ("शेती*", "शेतकरी*", "कृषी*", "कृषि*", "खेती*", "किसान*", "farm*", "agricultur*",
                     "crop*", "kvk", "icar", "पीक*", "फसल*", "बियाण*", "बीज*", "irrigat*", "fertiliz*",
                     "seed*", "agronom*", "ठिबक*", "drip*", "soil*", "how to grow", "planting", "harvest*",
                     "wheat", "paddy", "maize", "गहू", "धान", "गेहूं", "गेहूँ", "भात")


def external_intent(tokens: list[str]) -> str | None:
    if any(matches(tokens, term) for term in SCHEME_TERMS):
        return "government_schemes"
    if explicit_forecast(tokens) or weather_measurement(tokens):
        return "weather"
    if identified(tokens, CROP_ALIASES) or any(matches(tokens, term) for term in (
        "बाजार*", "मंडी*", "mandi", "market price*", "बाजारभाव*", "बाजार भाव*",
    )):
        if any(matches(tokens, term) for term in LIVE_TERMS["market_prices"]):
            return "market_prices"
    return None


def agriculture_related(tokens: list[str]) -> bool:
    return bool(identified(tokens, CROP_ALIASES)) or any(matches(tokens, item) for item in AGRICULTURE_TERMS)


def explicit_forecast(tokens: list[str]) -> bool:
    return any(matches(tokens, term) for term in FORECAST_TERMS) and not any(
        matches(tokens, term) for term in WEATHER_EXPLANATIONS
    )

FOLLOW_UP = {
    "old_leaves": ("जुन्या*", "जुनी", "पुराने*", "पुरानी*", "older*", "old", "junya", "purane"),
    "new_leaves": ("नवीन*", "नव्या*", "नए*", "नई*", "new*", "young*", "navin", "naye"),
    "pest_observed": ("कीड दिस*", "कीटक दिस*", "कीड़े दिख*", "insects underneath", "see insects", "keed diste"),
    "pest_absent": ("कीड नाही", "कीड़े नहीं", "no insect*", "no pest*"),
    "wet_soil": ("ओली*", "गीली*", "wet", "soggy"),
    "dry_soil": ("कोरडी*", "सूखी*", "dry"),
    "morning": ("सकाळी*", "सुबह*", "morning*"),
    "yes": ("होय", "हो", "हाँ", "हां", "yes", "haan"),
    "no": ("नाही", "नहीं", "no", "nahi"),
}


def normalize(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", text).casefold()
    pieces = []
    for char in text:
        category = unicodedata.category(char)
        if category in {"Cf", "Mn"} and char in {"\u200c", "\u200d", "\ufe0f"}:
            continue
        pieces.append(char if category[0] in "LMN" else " ")
    return "".join(pieces).split()


def matches(tokens: list[str], phrase: str) -> bool:
    stem = phrase.endswith("*")
    pattern = normalize(phrase.rstrip("*"))
    if not pattern:
        return False
    size = len(pattern)
    for offset in range(len(tokens) - size + 1):
        segment = tokens[offset:offset + size]
        if segment[:-1] == pattern[:-1]:
            if segment[-1] == pattern[-1] or (stem and segment[-1].startswith(pattern[-1])):
                return True
    return False


def identified(tokens: list[str], vocabulary: dict[str, tuple[str, ...]]) -> list[str]:
    return [key for key, terms in vocabulary.items() if any(matches(tokens, term) for term in terms)]


def live_intent(tokens: list[str]) -> str | None:
    if weather_measurement(tokens):
        return "weather"
    live = identified(tokens, LIVE_TERMS)
    if live and live[0] == "weather" and any(matches(tokens, term) for term in WEATHER_EXPLANATIONS):
        live.remove("weather")
    return live[0] if live else None
