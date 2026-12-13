import asyncio
import io
import json
import logging
import re
from datetime import datetime, timedelta, timezone
from time import perf_counter
from urllib.parse import urljoin, urlsplit

import httpx
import trafilatura
from typing import Literal

from pydantic import BaseModel, Field, ValidationError
from pypdf import PdfReader

from .geocoding import geocode
from .msp_reference import agmarknet_commodity_candidates, build_mandi_insight
from ..india_states import canonical_state
from .models import LocateArgs, WeatherArgs
from .public_http import PublicHTTP, public_ip
from .registry import ToolFailure
from .weather import WEATHER_SOURCE, forecast
from ..schemes import scheme_tool_payload

logger = logging.getLogger(__name__)
INDIA_TZ = timezone(timedelta(hours=5, minutes=30))


class WebSearchArgs(BaseModel):
    query: str = Field(
        min_length=2,
        max_length=240,
        description="Clean English search query (translate crop, disease, scheme, or question into English from any user language or STT spelling).",
    )
    time_range: Literal["week", "month", "year"] | None = Field(
        default=None,
        description="Limit to recent pages. Use week/month ONLY for breaking news or recent announcements; use year or omit for crop advice, MSP, and schemes.",
    )


class ReadPageArgs(BaseModel):
    url: str = Field(min_length=8, max_length=900)


class GetWeatherArgs(BaseModel):
    location: str = Field(
        min_length=2,
        max_length=120,
        description="Village, city, or district name in English (for example 'Delhi', 'Pune, Maharashtra', 'Ludhiana, Punjab'). Translate from the user's language.",
    )
    days: int = Field(default=3, ge=1, le=5)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)


class GetMandiPricesArgs(BaseModel):
    crop: str = Field(
        min_length=2,
        max_length=80,
        description="Crop or commodity name in English (for example 'Onion', 'Tomato', 'Wheat', 'Soybean', 'Cotton', 'Gram', 'Mustard'). Translate from the user's language.",
    )
    state: str | None = Field(
        default=None, max_length=80,
        description="Indian state name in English (for example 'Maharashtra', 'Punjab'). Leave empty to use the farmer's profile state.",
    )
    district: str | None = Field(default=None, max_length=80, description="Optional district name in English.")
    market: str | None = Field(default=None, max_length=80, description="Optional mandi/APMC market name in English.")


class ReminderArgs(BaseModel):
    text: str = Field(min_length=2, max_length=240)
    due_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class SchemeInfoArgs(BaseModel):
    scheme: str = Field(
        min_length=2,
        max_length=80,
        description="Scheme name in English, e.g. 'PM-KISAN', 'PMFBY crop insurance', 'drip subsidy PMKSY', 'PM-KUSUM solar pump', 'Kisan Credit Card', 'Soil Health Card', or 'all' when the farmer asks generally which government schemes are available for them.",
    )


TOOL_SPECS = [
    (
        "web_search",
        "Search verified Indian agricultural advisories (.gov.in / ICAR / PIB fast cache + live India web) for crop diseases, cultivation advice, MSP, schemes, subsidies, or any current/time-sensitive fact. Always pass an English query. Never use this for weather or live mandi prices.",
        WebSearchArgs,
        3600,
    ),
    (
        "read_page",
        "Read the text content of a public webpage or PDF URL returned by web_search.",
        ReadPageArgs,
        21600,
    ),
    (
        "get_weather",
        "Get current weather and multi-day forecast for an Indian village, taluka, or district. Always use this for weather.",
        GetWeatherArgs,
        1800,
    ),
    (
        "get_mandi_prices",
        "Get recent mandi market prices (Rs per quintal) for a crop in an Indian state/district/market. Defaults to the farmer's profile state. Always use this for crop prices.",
        GetMandiPricesArgs,
        10800,
    ),
    (
        "reminder",
        "Save a farming reminder for a future date (YYYY-MM-DD).",
        ReminderArgs,
        0,
    ),
    (
        "get_scheme_info",
        "Get verified details of government farmer schemes (benefit, eligibility, documents, how to apply, and every form field with how to fill it). ALWAYS use this first for PM-KISAN, PMFBY, PMKSY drip/sprinkler subsidy, PM-KUSUM, Kisan Credit Card, Soil Health Card, 'open <scheme>', form-filling help, or pass scheme='all' when the farmer asks what government schemes exist for them.",
        SchemeInfoArgs,
        0,
    ),
]


def _schema_no_titles(model: type[BaseModel]) -> dict:
    schema = model.model_json_schema()
    schema.pop("title", None)
    for prop in schema.get("properties", {}).values():
        prop.pop("title", None)
    return schema


def tool_schemas() -> list[dict]:
    return [
        {
            "type": "function",
            "function": {"name": name, "description": desc, "parameters": _schema_no_titles(model)},
        }
        for name, desc, model, _ in TOOL_SPECS
        if name != "read_page"
    ]


def _today() -> str:
    return datetime.now(INDIA_TZ).date().isoformat()


def _wrap(data, source: str, as_of_date: str | None = None, error: str | None = None) -> str:
    return json.dumps(
        {"data": data, "source": source, "as_of_date": as_of_date or _today(), "error": error},
        ensure_ascii=False,
    )


def weather_cache_key(lat: float, lon: float, days: int, hour: str | None = None) -> str:
    h = hour or datetime.now(INDIA_TZ).strftime("%Y-%m-%d-%H")
    return f"get_weather:{round(lat, 2):.2f},{round(lon, 2):.2f}:{days}:{h}"


class FinaleTools:
    def __init__(self, store, public_http: PublicHTTP, tavily_key: str = "", market_key: str = "", mandi_max_age_days: int = 3, live_feed=None):
        self.store = store
        self.public_http = public_http
        self.tavily_key = tavily_key.strip()
        self.market_key = market_key.strip()
        self.mandi_max_age_days = mandi_max_age_days
        self.live_feed = live_feed
        self.http = httpx.AsyncClient(timeout=8, follow_redirects=False)

    async def close(self):
        await self.http.aclose()

    async def run(
        self,
        name: str,
        raw_args: str,
        *,
        farmer_id: str | None = None,
        profile: dict | None = None,
        bypass_feed: bool = False,
    ) -> str:
        t0 = perf_counter()
        spec = next((item for item in TOOL_SPECS if item[0] == name), None)
        if not spec:
            return _wrap(None, name, error=f"Unknown tool: {name}")
        _, _, model, ttl = spec
        try:
            args = model.model_validate_json(raw_args)
        except ValidationError as exc:
            return _wrap(None, name, error=f"Invalid arguments: {exc.errors()[0]['msg']}")

        if name == "get_weather":
            return await self._run_weather_cached(args, profile=profile, ttl=ttl, t0=t0, bypass_feed=bypass_feed)
        if name == "get_scheme_info":
            payload = scheme_tool_payload(args.scheme, profile)
            if not payload:
                return _wrap(None, "Kisan Mitra scheme registry", error=f"Scheme not in verified list: {args.scheme}")
            return _wrap(payload, payload["official_url"], as_of_date=payload["verified_as_of"])
        if name == "get_mandi_prices" and not (args.state or "").strip():
            args = args.model_copy(update={"state": (profile or {}).get("state") or None})

        if not bypass_feed and self.live_feed is not None:
            if name == "get_mandi_prices" and not (args.district or "").strip() and not (args.market or "").strip():
                feed_hit = self.live_feed.get_cached_mandi(args.crop, args.state)
                if feed_hit:
                    logger.info("tool=get_mandi_prices live_feed=True ms=%.1f", (perf_counter() - t0) * 1000)
                    return json.dumps(feed_hit, ensure_ascii=False)
            elif name == "web_search" and args.time_range not in {"week", "month"}:
                feed_hit = self.live_feed.search_cached_advisory(args.query)
                if feed_hit:
                    logger.info("tool=web_search live_feed=True ms=%.1f", (perf_counter() - t0) * 1000)
                    return json.dumps(feed_hit, ensure_ascii=False)

        cache_key = f"{name}:{json.dumps(args.model_dump(mode='json'), sort_keys=True)}"
        if ttl > 0 and not bypass_feed:
            cached = self.store.cache_get(cache_key)
            if cached:
                logger.info("tool=%s cached=True ms=%.1f", name, (perf_counter() - t0) * 1000)
                return cached

        err = None
        try:
            if name == "web_search":
                out = await self._web_search(args)
            elif name == "read_page":
                out = await self._read_page(args)
            elif name == "get_mandi_prices":
                out = await self._get_mandi_prices(args, agmarknet_timeout=8.0 if bypass_feed else 3.5)
            else:
                out = self._reminder(args, farmer_id)
        except Exception as exc:
            err = f"{type(exc).__name__}: {exc}"
            out = _wrap(None, name, error=(str(exc)[:180] or type(exc).__name__))

        if err is None and ttl > 0:
            try:
                parsed_out = json.loads(out)
            except ValueError:
                parsed_out = {}
            out_err = parsed_out.get("error")
            has_usable_data = bool(parsed_out.get("data")) and (
                out_err is None or (isinstance(out_err, str) and out_err.startswith("stale_data"))
            )
            if out_err is None:
                self.store.cache_set(cache_key, out, ttl)
            if not bypass_feed and self.live_feed is not None and has_usable_data:
                if name == "web_search":
                    self.live_feed.save_learned_search(args.query, parsed_out)
                elif name == "get_mandi_prices" and not (args.district or "").strip() and not (args.market or "").strip():
                    self.live_feed.save_mandi_snapshot(args.crop, args.state, parsed_out)
        logger.info("tool=%s cached=False ms=%.1f error=%s", name, (perf_counter() - t0) * 1000, err)
        return out

    async def _run_weather_cached(
        self,
        args: GetWeatherArgs,
        *,
        profile: dict | None,
        ttl: int,
        t0: float,
        bypass_feed: bool = False,
    ) -> str:
        if not bypass_feed and self.live_feed is not None and args.lat is None and args.lon is None and args.days <= 3:
            feed_hit = self.live_feed.get_cached_weather(args.location)
            if feed_hit:
                logger.info("tool=get_weather live_feed=True ms=%.1f", (perf_counter() - t0) * 1000)
                return json.dumps(feed_hit, ensure_ascii=False)

        lat, lon = args.lat, args.lon
        place_label = args.location
        if (lat is None or lon is None) and profile and profile.get("lat") is not None and profile.get("lon") is not None:
            prof_names = {
                str(profile.get(k) or "").strip().lower()
                for k in ("location", "village", "taluka", "district")
                if profile.get(k)
            }
            req_loc = args.location.split(",")[0].strip().lower()
            if not prof_names or req_loc in prof_names:
                lat = float(profile["lat"])
                lon = float(profile["lon"])
                place_label = ", ".join(p for p in (profile.get("district") or profile.get("location"), profile.get("state")) if p) or args.location

        if lat is None or lon is None:
            parts = [p.strip() for p in args.location.split(",") if p.strip()]
            candidates = list(dict.fromkeys([args.location, *parts]))
            state_hint = (parts[-1].lower() if len(parts) > 1 else "") or str((profile or {}).get("state") or "").lower()
            place = None
            for q in candidates:
                locs = await geocode(self.public_http, LocateArgs(location=q))
                if locs.places:
                    in_state = [p for p in locs.places if state_hint and (p.admin1 or "").lower() == state_hint]
                    place = (in_state or locs.places)[0]
                    break
            if not place:
                return _wrap(None, WEATHER_SOURCE, error=f"Location not found: {args.location}")
            lat, lon = place.latitude, place.longitude
            place_label = f"{place.name}, {place.admin1 or ''}".strip(", ")

        cache_key = weather_cache_key(lat, lon, args.days)
        if ttl > 0 and not bypass_feed:
            cached = self.store.cache_get(cache_key)
            if cached:
                logger.info("tool=get_weather cached=True ms=%.1f", (perf_counter() - t0) * 1000)
                return cached

        err = None
        try:
            w = await forecast(self.public_http, WeatherArgs(latitude=lat, longitude=lon, forecast_days=args.days))
            data = {
                "place": place_label,
                "current": w.current.model_dump(mode="json"),
                "days": [d.model_dump(mode="json") for d in w.forecast],
            }
            out = _wrap(data, WEATHER_SOURCE)
        except Exception as exc:
            err = f"{type(exc).__name__}: {exc}"
            out = _wrap(None, WEATHER_SOURCE, error=(str(exc)[:180] or type(exc).__name__))

        if err is None and ttl > 0 and '"error": null' in out:
            self.store.cache_set(cache_key, out, ttl)
            if not bypass_feed and self.live_feed is not None and args.days <= 3:
                try:
                    self.live_feed.save_weather_snapshot(args.location, json.loads(out))
                except ValueError:
                    pass
        logger.info("tool=get_weather cached=False ms=%.1f error=%s", (perf_counter() - t0) * 1000, err)
        return out

    async def _web_search(self, args: WebSearchArgs) -> str:
        if self.tavily_key:
            payload = {
                "api_key": self.tavily_key,
                "query": args.query,
                "max_results": 5,
                "topic": "general",
                "country": "india",
                "include_answer": True,
                "exclude_domains": [
                    "instagram.com",
                    "facebook.com",
                    "youtube.com",
                    "tiktok.com",
                    "pinterest.com",
                    "x.com",
                    "twitter.com",
                ],
            }
            if args.time_range:
                payload["time_range"] = args.time_range
            resp = await self.http.post("https://api.tavily.com/search", json=payload)
            resp.raise_for_status()
            body = resp.json()
            results = [
                {
                    "title": r.get("title", "")[:160],
                    "url": r.get("url", ""),
                    "snippet": (r.get("content") or "")[:400],
                    "date": r.get("published_date"),
                }
                for r in body.get("results", [])[:5]
            ]
            out = json.loads(_wrap(results, "Tavily Search"))
            if body.get("answer"):
                out["summary"] = str(body["answer"])[:600]
            return json.dumps(out, ensure_ascii=False)
        return _wrap(None, "Tavily Search", error="Search API key not configured")

    async def _read_page(self, args: ReadPageArgs) -> str:
        target = args.url
        for _ in range(4):
            parts = urlsplit(target)
            if parts.scheme not in {"http", "https"} or not parts.hostname:
                raise ToolFailure("blocked_destination")
            await public_ip(parts.hostname)
            resp = await self.http.get(target, headers={"User-Agent": "KisanMitra/1.0"}, timeout=5.0)
            if resp.is_redirect:
                loc = resp.headers.get("location")
                if not loc:
                    raise ToolFailure("blocked_destination")
                target = urljoin(target, loc)
                continue
            resp.raise_for_status()
            data = resp.content[:1_000_000]
            ctype = resp.headers.get("content-type", "").lower()
            if "pdf" in ctype or target.lower().endswith(".pdf"):
                def _extract_pdf(raw_bytes: bytes) -> str:
                    reader = PdfReader(io.BytesIO(raw_bytes))
                    return "\n".join(page.extract_text() or "" for page in reader.pages[:6])

                text = await asyncio.to_thread(_extract_pdf, data)
                title = target.rsplit("/", 1)[-1] or "PDF Document"
            else:
                def _extract_html(raw_bytes: bytes) -> str:
                    html = raw_bytes.decode("utf-8", errors="ignore")
                    return trafilatura.extract(html) or ""

                text = await asyncio.to_thread(_extract_html, data)
                title = target
            return _wrap({"title": title[:200], "url": target, "text": text.strip()[:3000]}, target)
        raise ToolFailure("too_many_redirects")

    async def _get_weather(self, args: GetWeatherArgs) -> str:
        candidates = [args.location]
        if "," in args.location:
            candidates.extend(p.strip() for p in args.location.split(",")[1:] if p.strip())
        place = None
        for q in candidates:
            locs = await geocode(self.public_http, LocateArgs(location=q))
            if locs.places:
                place = locs.places[0]
                break
        if not place:
            return _wrap(None, WEATHER_SOURCE, error=f"Location not found: {args.location}")
        w = await forecast(self.public_http, WeatherArgs(latitude=place.latitude, longitude=place.longitude, forecast_days=args.days))
        data = {
            "place": f"{place.name}, {place.admin1 or ''}".strip(", "),
            "current": w.current.model_dump(mode="json"),
            "days": [d.model_dump(mode="json") for d in w.forecast],
        }
        return _wrap(data, WEATHER_SOURCE)

    async def _get_mandi_prices(self, args: GetMandiPricesArgs, *, agmarknet_timeout: float = 3.5) -> str:
        source = "data.gov.in AGMARKNET"
        candidates = agmarknet_commodity_candidates(args.crop)
        state_clean = canonical_state(args.state) if args.state else None

        async def _fetch_agmarknet(commodity_name: str, include_district: bool = True) -> list[dict]:
            params = {
                "api-key": self.market_key,
                "format": "json",
                "limit": 12,
                "filters[commodity]": commodity_name,
            }
            if state_clean:
                params["filters[state]"] = state_clean
            if include_district and args.district:
                params["filters[district]"] = args.district.title()
            if include_district and args.market:
                params["filters[market]"] = args.market.title()
            resp = await self.http.get(
                "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070",
                params=params,
                timeout=agmarknet_timeout,
            )
            resp.raise_for_status()
            return resp.json().get("records", []) or []

        records: list[dict] = []
        api_err: str | None = None
        if self.market_key:
            for cand in candidates:
                try:
                    records = await _fetch_agmarknet(cand, include_district=True)
                    if not records and (args.district or args.market) and state_clean:
                        records = await _fetch_agmarknet(cand, include_district=False)
                except httpx.HTTPError as exc:
                    api_err = f"Agmarknet API unavailable ({type(exc).__name__})"
                    break
                if records:
                    break
        else:
            api_err = "Mandi API key not configured"

        if not records:
            if self.tavily_key:
                fallback_out = await self._mandi_tavily_fallback(args, state_clean)
                if fallback_out is not None:
                    return fallback_out
            insight_only = build_mandi_insight(args.crop, [], state=state_clean)
            err_text = api_err or f"No mandi price records found for {args.crop} in {state_clean or 'India'}"
            out_err = json.loads(_wrap(None, source, error=err_text))
            if insight_only:
                out_err["mandi_insight"] = insight_only
            return json.dumps(out_err, ensure_ascii=False)

        def parse_dt(raw: str):
            for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
                try:
                    return datetime.strptime(raw.strip(), fmt).date()
                except ValueError:
                    pass
            return None

        parsed = []
        for r in records:
            dt = parse_dt(r.get("arrival_date", ""))
            parsed.append((dt, {
                "market": r.get("market"),
                "district": r.get("district"),
                "commodity": r.get("commodity"),
                "variety": r.get("variety"),
                "date": dt.isoformat() if dt else r.get("arrival_date"),
                "min": r.get("min_price"),
                "max": r.get("max_price"),
                "modal": r.get("modal_price"),
                "unit": "Rs/quintal",
            }))
        parsed.sort(key=lambda x: x[0] or datetime.min.date(), reverse=True)
        newest_dt = parsed[0][0]
        top_items = [item for _, item in parsed[:5]]
        as_of = newest_dt.isoformat() if newest_dt else _today()
        today = datetime.now(INDIA_TZ).date()
        is_stale = bool(newest_dt and (today - newest_dt).days > self.mandi_max_age_days)
        err_msg = f"stale_data: newest record is from {newest_dt.isoformat()}" if is_stale else None

        out = json.loads(_wrap(top_items, source, as_of_date=as_of, error=err_msg))
        insight = build_mandi_insight(args.crop, top_items, state=state_clean, as_of_date=as_of, is_stale=is_stale)
        if insight:
            out["mandi_insight"] = insight
        return json.dumps(out, ensure_ascii=False)

    async def _mandi_tavily_fallback(self, args: GetMandiPricesArgs, state_clean: str | None) -> str | None:
        loc_parts = [p for p in (args.market, args.district, state_clean or "India") if p]
        loc_str = " ".join(loc_parts)
        q = f"{args.crop} mandi price today {loc_str} modal rate Rs per quintal"
        try:
            web_raw = await self._web_search(WebSearchArgs(query=q[:240], time_range="week"))
            web_env = json.loads(web_raw)
        except Exception as exc:
            logger.warning("Tavily mandi fallback failed (%s)", type(exc).__name__)
            return None

        hits = web_env.get("data") if isinstance(web_env.get("data"), list) else []
        if not hits:
            return None

        # Extract explicitly stated "₹ / Rs <num> per quintal" rates (never kg rates) for MandiMspCard
        qtl_re = re.compile(
            r"(?:₹|rs\.?|inr)\s*(\d[\d,]*(?:\.\d+)?)\s*(?:/|-|\s+per\s+)\s*(?:quintal|qtl)\b",
            re.IGNORECASE,
        )
        market_re = re.compile(r"\bin\s+([A-Z][A-Za-z() \-]{2,28}?)(?:\s+mandi|\s*,|\s+is\b)", re.IGNORECASE)
        extracted: list[dict] = []
        seen_markets: set[str] = set()
        for h in hits:
            if not isinstance(h, dict):
                continue
            blob = f"{h.get('title') or ''}. {h.get('snippet') or ''}"
            m_price = qtl_re.search(blob)
            if not m_price:
                continue
            try:
                val = float(m_price.group(1).replace(",", ""))
            except ValueError:
                continue
            if not (200 <= val <= 60000):
                continue
            m_mkt = market_re.search(blob)
            mkt_name = (
                m_mkt.group(1).strip(" -")
                if m_mkt
                else (args.market or args.district or state_clean or "Mandi Report")
            )
            if mkt_name.lower() in seen_markets:
                continue
            seen_markets.add(mkt_name.lower())
            extracted.append({
                "market": mkt_name[:40],
                "district": args.district or state_clean or "",
                "commodity": args.crop.title(),
                "date": h.get("date") or _today(),
                "min": None,
                "max": None,
                "modal": str(round(val)),
            })

        today = _today()
        out = {
            "data": hits[:4],
            "summary": web_env.get("summary") or "",
            "source": "Live Mandi Web Report (Tavily)",
            "as_of_date": today,
            "error": None,
        }
        insight = build_mandi_insight(args.crop, extracted, state=state_clean, as_of_date=today, is_stale=False)
        if insight:
            out["mandi_insight"] = insight
        return json.dumps(out, ensure_ascii=False)

    def _reminder(self, args: ReminderArgs, farmer_id: str | None) -> str:
        if not farmer_id:
            return _wrap(None, "SQLite", error="Sign in required to save reminders")
        due = datetime.strptime(args.due_date, "%Y-%m-%d").date()
        if due < datetime.now(INDIA_TZ).date():
            return _wrap(None, "SQLite", error="Reminder date cannot be in the past")
        row = self.store.create_reminder(farmer_id, args.text, args.due_date)
        return _wrap({"id": row["id"], "text": row["text"], "due_date": row["due_date"]}, "SQLite")
