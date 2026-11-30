import unicodedata

CROP_ALIASES = {
    "tomato": ("tomato*", "tamatar*", "tometo*", "tomatocha", "टोमॅटो*", "टोमाटो*", "टमाटर*", "टमाटो*"),
    "onion": ("onion*", "kanda", "kandy*", "pyaz", "pyaaz", "कांद*", "प्याज*", "प्याज़*"),
    "soybean": ("soybean*", "soya bean*", "soyabean*", "soya*", "सोयाबीन*"),
    "cotton": ("cotton", "kapus", "kapas", "कापूस", "कापस*", "कपास*"),
    "sugarcane": ("sugarcane", "sugar cane", "oos", "ganna", "ऊस*", "उसाच*", "गन्न*", "ईख"),
}

LIVE_TERMS = {
    "weather": ("हवामान*", "पाऊस*", "पावसाचा अंदाज", "मौसम*", "बारिश*", "weather", "forecast*", "rain", "rainfall", "paus"),
    "market_prices": ("बाजारभाव*", "बाजार भाव*", "मंडी भाव*", "मंडी में", "मंडी का", "दर काय", "भाव*", "कीमत*", "market price*", "market rate*", "mandi price*", "price*", "mandi bhav", "bajar bhav"),
}

FORECAST_TERMS = (
    "हवामान*", "पावसाचा अंदाज", "पाऊस पडेल", "पाऊस येईल", "उद्या पाऊस",
    "मौसम*", "बारिश होगी", "बारिश कब", "कल बारिश", "weather", "forecast*", "will it rain", "rain tomorrow",
)


def explicit_forecast(tokens: list[str]) -> bool:
    return any(matches(tokens, term) for term in FORECAST_TERMS)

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
    live = identified(tokens, LIVE_TERMS)
    return live[0] if live else None
