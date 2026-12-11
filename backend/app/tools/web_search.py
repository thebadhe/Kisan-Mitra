import asyncio
import re
import unicodedata
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

import httpx

from ..offline.intent_engine import normalize
from .models import SearchArgs, SearchHit, SearchResults
from .public_http import AGRICULTURE_DOMAINS, SCHEME_DOMAINS, safe_url
from .registry import ToolFailure

SEARCH_HOST = "html.duckduckgo.com"
AGRICULTURE_LINKS = (
    ("Indian Council of Agricultural Research", "https://icar.gov.in/"),
    ("Department of Agriculture and Farmers Welfare", "https://agriwelfare.gov.in/"),
    ("Tamil Nadu Agricultural University · Agritech", "https://agritech.tnau.ac.in/agriculture/"),
)
INJECTION = re.compile(r"ignore (?:all |the )?(?:previous|prior) instructions|system prompt|"
                       r"developer message|you are chatgpt|execute (?:this |the )?command|"
                       r"\[/?(?:system|assistant|inst)\]|पूर्वीच्या सूचना दुर्लक्ष|पिछले निर्देशों को अनदेखा", re.I)
SOFT_ERROR = re.compile(r"request failed with status code|\b404\s+(?:not found|page)|\baccess denied\b|"
                        r"checking your browser|verify (?:that )?you are (?:a )?human", re.I)


def safe_title(value: str) -> str:
    value = "".join(char for char in value if unicodedata.category(char)[0] != "C")
    return " ".join(value.split())[:160]


def verified_hits(result: SearchResults) -> bool:
    return any(hit.verified for hit in result.hits)


class PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skipped = []
        self.visible = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "svg", "template", "noscript"}:
            self.skipped.append(tag)

    def handle_endtag(self, tag):
        if self.skipped and tag == self.skipped[-1]:
            self.skipped.pop()

    def handle_data(self, text):
        if not self.skipped and text.strip():
            self.visible.append(text.strip())


class WebSearch:
    def __init__(self, http, enabled: bool):
        self.http = http
        self.search_enabled = enabled

    async def _ddgs(self, query, limit):
        from ddgs.engines.duckduckgo import Duckduckgo
        from lxml.etree import ParserError

        class GuardedBackend(Duckduckgo):
            def __init__(self):
                # Use the DDGS query builder and parser with the app's guarded HTTPX transport.
                pass

        backend = GuardedBackend()
        payload = backend.build_payload(query, "in-en", "moderate", None)
        page, _, _ = await self.http.get(backend.search_url, frozenset({SEARCH_HOST}),
                                         params=payload, max_bytes=250_000)
        try:
            results = backend.post_extract_results(backend.extract_results(page.decode("utf-8", errors="replace")))
        except (ParserError, ValueError) as exc:
            raise ToolFailure("search_unavailable") from exc
        return results[:limit]

    async def _discover(self, args, domains, topic):
        if not self.search_enabled:
            raise ToolFailure("search_disabled")
        # No user URL, HTML or operator is interpreted or fetched here.
        suffix = {"schemes": " India farming scheme site:myscheme.gov.in",
                  "agriculture": " India agriculture (site:icar.gov.in OR site:tnau.ac.in OR site:agriwelfare.gov.in)",
                  "all": " India agriculture"}
        query = " ".join(normalize(args.query))[:250] + suffix[topic]
        async with asyncio.timeout(4.5):
            raw = await self._ddgs(query, args.max_results)
        hits = []
        seen = set()
        for row in raw[:args.max_results]:
            try:
                destination = row.href
                parts = urlsplit(destination)
                if parts.hostname in {"duckduckgo.com", SEARCH_HOST} and parts.path == "/l/":
                    destination = parse_qs(parts.query).get("uddg", [""])[0]
                url = str(safe_url(destination, domains))
                title = safe_title(row.title)
                if title and not INJECTION.search(title) and url not in seen:
                    hits.append(SearchHit(title=title, url=url))
                    seen.add(url)
            except (ToolFailure, ValueError):
                continue
        return hits

    async def search(self, args: SearchArgs) -> SearchResults:
        return SearchResults(hits=await self._discover(args, AGRICULTURE_DOMAINS | SCHEME_DOMAINS, "all"))

    async def _verify_page(self, candidate, domains, *, discovery=False):
        try:
            async with asyncio.timeout(3.8):
                raw, content_type, url = await self.http.get(candidate.url, domains, redirects=2, max_bytes=98_304)
            if not content_type.startswith(("text/html", "text/plain")):
                return None
            page = PageText()
            page.feed(raw.decode("utf-8", errors="replace"))
            visible = " ".join(page.visible)
            if len(visible) < 120 or INJECTION.search(visible) or SOFT_ERROR.search(visible):
                return None
            if discovery:
                significant = {word for word in normalize(candidate.title) if len(word) >= 4}
                if not significant.intersection(normalize(visible)):
                    return None
            return candidate.model_copy(update={"url": url, "verified": True})
        except (ToolFailure, TimeoutError, ValueError, OSError, httpx.HTTPError):
            return None

    async def official(self, args, domains, links, topic):
        try:
            candidates = await self._discover(args, domains, topic)
        except (ToolFailure, OSError, TimeoutError, httpx.HTTPError):
            candidates = []
        fallback = [SearchHit(title=title, url=url) for title, url in links]
        chosen = list({hit.url: hit for hit in [*candidates[:2], *fallback]}.values())[:3]
        discovered = {hit.url for hit in candidates}
        checked = await asyncio.gather(*(self._verify_page(hit, domains, discovery=hit.url in discovered)
                                         for hit in chosen))
        verified = [hit for hit in checked if hit]
        return SearchResults(hits=(verified or fallback)[:args.max_results],
                             provider="DDGS + official pages" if candidates else "Official reference links")

    async def agriculture(self, args: SearchArgs) -> SearchResults:
        return await self.official(args, AGRICULTURE_DOMAINS, AGRICULTURE_LINKS, "agriculture")
