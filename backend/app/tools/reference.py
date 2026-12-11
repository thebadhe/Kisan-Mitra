import re
from urllib.parse import quote

from ..offline.intent_engine import matches, normalize, requests_current_info
from ..safety import CHEMICALS
from ..api.models import Source
from .models import KnowledgeArgs, ReferenceResult
from .public_http import get_json
from .web_search import INJECTION, safe_title

QUESTION_START = ("what is", "what are", "define", "explain", "why does", "how does", "what causes", "tell me about")
QUESTION_END = ("म्हणजे काय", "काय असते", "कसे तयार होते", "कसा तयार होतो", "क्या है", "क्या होता है",
                "क्या होती है", "कैसे बनता है", "कैसे बनती है")
CONNECTORS = {"a", "an", "the", "have", "has", "form", "happen", "happens", "occur", "occurs"}


def reference_topic(tokens: list[str]) -> str | None:
    if requests_current_info(tokens) or any(matches(tokens, term) for term in CHEMICALS):
        return None
    for start in QUESTION_START:
        words = start.split()
        if tokens[:len(words)] == words:
            topic = [token for token in tokens[len(words):] if token not in CONNECTORS]
            break
    else:
        topic = []
        for ending in QUESTION_END:
            words = ending.split()
            if tokens[-len(words):] == words:
                topic = tokens[:-len(words)]
                break
    text = " ".join(topic)
    return text if 1 <= len(topic) <= 6 and 2 <= len(text) <= 100 else None


def comparable(text: str) -> str:
    # Join compound words and normalize common dental clusters and English plurals for ranking.
    return "".join(word.removesuffix("s") if word.isascii() and len(word) > 4 else word
                   for word in normalize(text)).replace("न्द्र", "ंद्र")


async def lookup_reference(http, args: KnowledgeArgs) -> ReferenceResult:
    host = f"{args.language}.wikipedia.org"
    data = await get_json(http, f"https://{host}/w/api.php", host, {
        "action": "query", "generator": "search", "gsrsearch": args.query, "gsrnamespace": 0,
        "gsrlimit": 3, "prop": "extracts|pageprops", "exintro": 1, "explaintext": 1, "exlimit": 3,
        "exchars": 700, "format": "json", "formatversion": 2,
    })
    query = data.get("query")
    pages = query.get("pages") if isinstance(query, dict) else None
    if not isinstance(pages, list):
        return ReferenceResult()
    topic = comparable(args.query)
    best_score = 0
    best = ReferenceResult()
    for page in pages:
        if not isinstance(page, dict) or not isinstance(page.get("extract"), str):
            continue
        if "disambiguation" in (page.get("pageprops") or {}):
            continue
        title = safe_title(str(page.get("title", "")))
        raw = page["extract"]
        if not title or not raw or INJECTION.search(title) or INJECTION.search(raw):
            continue
        title_key = comparable(title)
        # The exact article name or a lead that defines the requested phrase is required.
        score = 2 if title_key == topic else 1 if topic in comparable(raw[:300]) and any(
            comparable(word) in title_key for word in normalize(args.query) if len(word) >= 4
        ) else 0
        if score <= best_score:
            continue
        excerpt = " ".join(raw.split())
        sentences = re.findall(r".+?[.!?।](?:\s|$)", excerpt)
        excerpt = " ".join(sentence.strip() for sentence in sentences[:3])
        if len(excerpt) < 30:
            continue
        best_score = score
        article = quote(title.replace(" ", "_"), safe="")
        best = ReferenceResult(excerpt=excerpt, source=Source(label=f"Wikipedia · {title}",
                                                             url=f"https://{host}/wiki/{article}"))
    return best
