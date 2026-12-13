import re

URL_RE = re.compile(r"https?://\S+")
MD_RE = re.compile(r"[*_`#>]+")
THOUSANDS_RE = re.compile(r"(?<=\d),(?=\d)")
SPACE_RE = re.compile(r"\s+")
EMOJI_RE = re.compile(r"[\U00010000-\U0010ffff\u2600-\u27bf]", flags=re.UNICODE)

SCRIPT_RANGES = {
    "mr": (0x0900, 0x097F),
    "hi": (0x0900, 0x097F),
    "kn": (0x0C80, 0x0CFF),
    "ta": (0x0B80, 0x0BFF),
    "te": (0x0C00, 0x0C7F),
    "ml": (0x0D00, 0x0D7F),
}


def clean_text(text: str) -> str:
    text = URL_RE.sub("", text)
    text = EMOJI_RE.sub("", text)
    text = MD_RE.sub(" ", text)
    text = THOUSANDS_RE.sub("", text)
    return SPACE_RE.sub(" ", text).strip()


def clean_for_speech(text: str, language: str = "en") -> str:
    return clean_text(text)


CURRENCY_WORDS = {
    "mr": " रुपये ",
    "hi": " रुपये ",
    "en": " rupees ",
    "kn": " ರೂಪಾಯಿ ",
    "ta": " ரூபாய் ",
    "te": " రూపాయలు ",
    "ml": " രൂപ ",
}


PERCENT_WORDS = {
    "mr": " टक्के",
    "hi": " प्रतिशत",
    "en": " percent",
    "kn": " ಶೇಕಡಾ",
    "ta": " சதவீதம்",
    "te": " శాతం",
    "ml": " ശതമാനം",
}
RS_PREFIX_RE = re.compile(r"\bRs\.?\s*(?=\d)", flags=re.IGNORECASE)
PCT_RE = re.compile(r"(?<=\d)\s*%")


def replace_symbols_for_lang(text: str, language: str = "en") -> str:
    if "₹" in text:
        word = CURRENCY_WORDS.get(language, " rupees ")
        text = text.replace("₹", word)
    if "Rs" in text or "rs" in text:
        cword = CURRENCY_WORDS.get(language, " rupees ").strip()
        text = RS_PREFIX_RE.sub(f"{cword} ", text)
    if "%" in text:
        pword = PERCENT_WORDS.get(language, " percent")
        text = PCT_RE.sub(pword, text)
    return SPACE_RE.sub(" ", text).strip()


def clean_answer_fields(ans):
    lang = getattr(ans, "language", "en") or "en"
    headline = replace_symbols_for_lang(clean_text(ans.headline) or ans.headline.strip(), lang)
    raw_exp = getattr(ans, "explanation", None)
    explanation = replace_symbols_for_lang(clean_text(raw_exp), lang) if raw_exp else None
    steps = [replace_symbols_for_lang(s, lang) for s in (clean_text(st) for st in ans.steps) if s]
    question = replace_symbols_for_lang(clean_text(ans.question), lang) if ans.question else None
    context_note = replace_symbols_for_lang(clean_text(ans.context_note), lang) if ans.context_note else None
    follow_ups = [replace_symbols_for_lang(f, lang) for f in (clean_text(fq) for fq in ans.follow_ups) if f]
    return ans.model_copy(
        update={
            "headline": headline,
            "explanation": explanation or None,
            "steps": steps,
            "question": question or None,
            "context_note": context_note or None,
            "follow_ups": follow_ups,
        }
    )


def build_speech(ans) -> list[dict[str, str]]:
    segments: list[dict[str, str]] = []
    if getattr(ans, "headline", None):
        segments.append({"key": "headline", "text": ans.headline})
    if getattr(ans, "explanation", None):
        segments.append({"key": "explanation", "text": ans.explanation})
    for idx, step in enumerate(getattr(ans, "steps", None) or []):
        if step:
            segments.append({"key": f"step-{idx}", "text": step})
    if getattr(ans, "context_note", None):
        segments.append({"key": "context", "text": ans.context_note})
    if getattr(ans, "question", None):
        segments.append({"key": "question", "text": ans.question})
    return segments


def wrong_script(text: str, language: str) -> bool:
    letters = [ch for ch in text if ch.isalpha()]
    if not letters:
        return False
    if language == "en":
        return sum(ch.isascii() for ch in letters) < len(letters) * 0.5
    bounds = SCRIPT_RANGES.get(language)
    if not bounds:
        return False
    lo, hi = bounds
    return sum(lo <= ord(ch) <= hi for ch in letters) < len(letters) * 0.4
