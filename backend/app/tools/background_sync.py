import asyncio
import json
import logging
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import time

from ..india_states import canonical_state
from .msp_reference import CROP_REGISTRY, build_mandi_insight, resolve_crop_key

logger = logging.getLogger(__name__)
INDIA_TZ = timezone(timedelta(hours=5, minutes=30))
OFFICIAL_SUFFIXES = ("gov.in", "nic.in", "ac.in", "icar.org.in")

HOURLY_TTL_SECONDS = 3600        # 1 hour for weather & mandi prices
DAILY_TTL_SECONDS = 86400        # 24 hours for schemes, MSP & crop/gov.in advisories
LOOP_CHECK_SECONDS = 900         # Check every 15 minutes in background loop

DEFAULT_WEATHER_HUBS = (
    "Pune, Maharashtra",
    "Nashik, Maharashtra",
    "Nagpur, Maharashtra",
    "Ludhiana, Punjab",
    "Lucknow, Uttar Pradesh",
    "Bhopal, Madhya Pradesh",
    "Jaipur, Rajasthan",
    "Bengaluru, Karnataka",
)

DEFAULT_MANDI_PAIRS = (
    ("Maharashtra", "Onion"),
    ("Maharashtra", "Tomato"),
    ("Maharashtra", "Soyabean"),
    ("Maharashtra", "Cotton"),
    ("Punjab", "Wheat"),
    ("Punjab", "Paddy(Dhan)(Common)"),
    ("Madhya Pradesh", "Wheat"),
    ("Madhya Pradesh", "Bengal Gram(Gram)(Whole)"),
    ("Rajasthan", "Mustard"),
    ("Uttar Pradesh", "Potato"),
)

# Curated daily topics pre-fetched in background (Tavily + official .gov.in/.icar.org.in pages)
DAILY_TOPICS = (
    {
        "id": "wheat_advisory",
        "title": "Wheat Crop & Yellow Rust Advisory (ICAR-IIWBR)",
        "query": "ICAR IIWBR wheat yellow stripe rust management irrigation fertilizer advisory India",
        "keywords": (
            "wheat", "yellow rust", "stripe rust", "brown rust", "gahu", "gehu", "tambera", "ratua",
            "गहू", "गव्हा", "गव्हावर", "तांबेरा", "पिवळा तांबेरा", "गेहूं", "गेहूँ", "पीला रतुआ", "रतुआ",
        ),
        "seed_summary": (
            "ICAR-IIWBR Wheat Advisory: Scout wheat fields regularly in cool, humid winter weather for yellow/stripe rust "
            "(yellow powdery stripes parallel to leaf veins). Avoid excess urea/nitrogen and waterlogging. "
            "Irrigate at critical stages (CRI at 21 days, tillering, jointing, flowering, milking). "
            "For rust outbreaks, consult nearest KVK/agriculture office and follow label-approved fungicide instructions."
        ),
        "seed_sources": [
            {"title": "ICAR-Indian Institute of Wheat and Barley Research (IIWBR)", "url": "https://iiwbr.icar.gov.in/"},
        ],
    },
    {
        "id": "rabi_msp_low_cost_crops",
        "title": "Indian Rabi & Kharif MSP Rates and Low-Cost Profitable Winter Crops",
        "query": "India government MSP rates wheat gram mustard lentil rabi profitable low cost crops PIB agriwelfare",
        "keywords": (
            "msp", "minimum support price", "low cost", "low-cost", "low risk", "profit", "profitable",
            "no investment", "less water", "winter crop", "rabi crop", "which crop",
            "हमीभाव", "किमान आधारभूत किंमत", "कमी खर्चात", "कमी खर्च", "नफा", "तोटा", "कोणते पीक", "रब्बी", "प्रोडक्ट",
            "एमएसपी", "समर्थन मूल्य", "कम लागत", "मुनाफा", "फायदा", "कौन सी फसल", "रबी",
        ),
        "seed_summary": (
            "Official CCEA MSP Rates (PIB): Rabi 2027-28 (approved 30 Sept 2026) — Wheat Rs 2610/quintal, "
            "Gram (Chana) Rs 5958/quintal, Rapeseed & Mustard Rs 6613/quintal, Lentil (Masur) Rs 7390/quintal, "
            "Barley Rs 2286/quintal, Safflower Rs 7215/quintal. "
            "Kharif 2026-27 (approved 13 May 2026) — Paddy Common Rs 2441/quintal, Soybean Yellow Rs 5708/quintal, "
            "Cotton Medium Staple Rs 8267/quintal (Long Staple Rs 8667), Maize Rs 2410/quintal, Tur Rs 8450/quintal, "
            "Moong Rs 8780/quintal, Groundnut Rs 7517/quintal, Bajra Rs 2900/quintal, Jowar Hybrid Rs 4023/quintal. "
            "Low-cost winter crops include Chickpea/Gram (low irrigation, nitrogen-fixing), Mustard, Lentil, and leafy coriander/fenugreek."
        ),
        "seed_sources": [
            {"title": "Department of Agriculture & Farmers Welfare (MSP & Crops)", "url": "https://agriwelfare.gov.in/"},
            {"title": "Press Information Bureau (PIB Agriculture)", "url": "https://pib.gov.in/"},
        ],
    },
    {
        "id": "govt_schemes_subsidies",
        "title": "Government Schemes & Subsidies for Indian Farmers (PM-KISAN, PMFBY, PM-KUSUM)",
        "query": "PM-KISAN installment status PMFBY crop insurance PM-KUSUM solar pump drip subsidy scheme India gov.in",
        "keywords": (
            "scheme", "subsidy", "pm-kisan", "pm kisan", "pmkisan", "pmfby", "insurance", "kusum",
            "solar pump", "drip subsidy", "installment", "kyc", "yojana",
            "योजना", "अनुदान", "सबसिडी", "पीएम किसान", "पीएम-किसान", "सन्मान निधी", "हप्ता", "पीक विमा", "सोलर पंप",
            "सरकारी योजना", "सब्सिडी", "सम्मान निधि", "किस्त", "फसल बीमा", "कुसुम",
        ),
        "seed_summary": (
            "Key central farmer schemes: (1) PM-KISAN provides Rs 6000 per year in three installments via DBT — verify e-KYC and "
            "beneficiary status on pmkisan.gov.in; (2) PMFBY covers crop yield losses from weather/pests — enroll before seasonal cut-off on pmfby.gov.in; "
            "(3) PM-KUSUM & Per Drop More Crop (PMKSY) offer subsidies on solar pumps and drip/sprinkler micro-irrigation via state agriculture portals."
        ),
        "seed_sources": [
            {"title": "PM-KISAN Official Portal", "url": "https://pmkisan.gov.in/"},
            {"title": "Pradhan Mantri Fasal Bima Yojana (PMFBY)", "url": "https://pmfby.gov.in/"},
            {"title": "MyScheme Government Schemes Portal", "url": "https://www.myscheme.gov.in/"},
        ],
    },
    {
        "id": "onion_tomato_horticulture",
        "title": "Tomato, Onion & Potato Disease, Irrigation and Storage Advisory (ICAR)",
        "query": "ICAR tomato yellow leaf spot blight onion thrips purple blotch storage rot management India",
        "keywords": (
            "tomato", "onion", "potato", "yellow spot", "leaf spot", "blight", "leaf curl", "thrips", "rotting", "storage",
            "टोमॅटो", "कांदा", "कांद्या", "बटाटा", "पिवळे डाग", "करपा", "मावा", "थ्रिप्स", "सड", "साठवणूक",
            "टमाटर", "प्याज", "आलू", "पीले धब्बे", "झुलसा", "थ्रिप्स", "भंडारण", "सड़न",
        ),
        "seed_summary": (
            "ICAR Horticulture Advisory: For tomato yellow leaf spots/early blight, remove lower infected leaves, avoid overhead irrigation, "
            "ensure drainage, and check for whiteflies/mites under leaves before using KVK-recommended sprays. "
            "For onion thrips & purple blotch, use blue/yellow sticky traps, drip irrigation, and cure bulbs thoroughly in ventilated shade before storage."
        ),
        "seed_sources": [
            {"title": "ICAR-Directorate of Onion and Garlic Research (DOGR)", "url": "https://dogr.icar.gov.in/"},
            {"title": "ICAR-Indian Institute of Horticultural Research (IIHR)", "url": "https://www.iihr.res.in/"},
        ],
    },
    {
        "id": "pulses_oilseeds_cotton_sugarcane",
        "title": "Soybean, Chickpea, Mustard, Cotton & Sugarcane Pest and Nutrient Management",
        "query": "ICAR chickpea pod borer soybean caterpillar cotton pink bollworm sugarcane drip fertilizer management India",
        "keywords": (
            "soybean", "chickpea", "gram", "mustard", "cotton", "sugarcane", "paddy", "rice", "maize",
            "caterpillar", "pod borer", "bollworm", "aphid", "intercropping",
            "सोयाबीन", "हरभरा", "मोहरी", "कापूस", "ऊस", "भात", "धान", "मका", "अळी", "बोंडअळी", "मावा", "बहुपीक",
            "चना", "सरसों", "कपास", "गन्ना", "धान", "मक्का", "इल्ली", "माहू", "मिश्रित खेती",
        ),
        "seed_summary": (
            "IPM & Nutrient Advisory: Install pheromone traps and bird perches early for chickpea pod borer (Helicoverpa) and cotton pink bollworm; "
            "use neem-based (Azadirachtin) sprays at early egg/larval stage. Practice intercropping (e.g. chickpea + coriander/linseed, sugarcane + onion/gram) "
            "and soil-test-based balanced NPK + organic FYM application."
        ),
        "seed_sources": [
            {"title": "Indian Council of Agricultural Research (ICAR)", "url": "https://icar.org.in/"},
            {"title": "TNAU Agritech Crop Protection Portal", "url": "https://agritech.tnau.ac.in/agriculture/"},
        ],
    },
    {
        "id": "fodder_fallow_allied_income",
        "title": "Fodder Grass, Fallow Land & Allied Farm Side-Income Advisory",
        "query": "ICAR IGFRI fodder grass Napier Marvel grass fallow land dairy mushroom farm side income India",
        "keywords": (
            "fodder", "grass", "napier", "fallow", "empty land", "without planting", "mushroom", "dairy", "goat", "side income",
            "गवत", "गवतातून", "चारा", "नेपियर", "पडीक", "अळिंबी", "मशरूम", "पूरक व्यवसाय",
            "घास", "चारा", "नेपियर", "खाली जमीन", "मशरूम", "साइड इनकम",
        ),
        "seed_summary": (
            "Fallow Land & Fodder Income (ICAR-IGFRI): Farmers can earn steady low-cost income from perennial fodder grasses like Super Napier, "
            "Marvel, or Stylo/Subabul sold to local dairy farmers, harvesting natural dry fodder/hay, leasing grazing/fodder plots, "
            "or running low-space allied units like oyster mushroom bags, vermicompost beds, or backyard poultry."
        ),
        "seed_sources": [
            {"title": "ICAR-Indian Grassland and Fodder Research Institute (IGFRI)", "url": "https://igfri.icar.gov.in/"},
        ],
    },
)


def _now_iso() -> str:
    return datetime.now(INDIA_TZ).isoformat(timespec="seconds")


def _today_iso() -> str:
    return datetime.now(INDIA_TZ).date().isoformat()


def _is_official_url(url: str | None) -> bool:
    if not url or "://" not in url:
        return False
    host = (url.split("://", 1)[1].split("/", 1)[0] or "").lower().strip(".")
    return any(host == s or host.endswith(f".{s}") for s in OFFICIAL_SUFFIXES)


def _norm_place_key(place: str) -> str:
    return re.sub(r"\s+", " ", (place or "").strip().lower())


def _norm_tokens(text: str) -> set[str]:
    cleaned = re.sub(r"[^\w\u0900-\u0D7F]+", " ", (text or "").lower())
    return {tok for tok in cleaned.split() if len(tok) >= 2}


def _keyword_score(question_lower: str, q_tokens: set[str], keywords: tuple[str, ...] | list[str]) -> int:
    score = 0
    for kw in keywords:
        k = kw.lower().strip()
        if not k:
            continue
        if " " in k:
            if k in question_lower:
                score += 4
        elif k in q_tokens or any(t.startswith(k) for t in q_tokens if len(k) >= 3):
            score += 2
    return score


class BackgroundFeedSync:
    """Maintains `.kisan-data/live_feed.json` via background hourly/daily jobs and serves <1ms lookups."""

    def __init__(self, feed_path: Path, store=None, tools=None):
        self.feed_path = feed_path
        self.store = store
        self.tools = tools
        self._lock = asyncio.Lock()
        self._task: asyncio.Task | None = None
        self._data: dict = self._load_or_init()

    def _default_skeleton(self) -> dict:
        today = _today_iso()
        advisories = {}
        for t in DAILY_TOPICS:
            advisories[t["id"]] = {
                "id": t["id"],
                "title": t["title"],
                "keywords": list(t["keywords"]),
                "summary": t["seed_summary"],
                "sources": list(t["seed_sources"]),
                "excerpts": [],
                "as_of_date": today,
                "fetched_at": 0,
                "synced": False,
            }
        return {
            "version": 1,
            "hourly_synced_at": None,
            "hourly_epoch": 0,
            "daily_synced_at": None,
            "daily_epoch": 0,
            "weather": {},
            "mandi_prices": {},
            "advisories": advisories,
            "learned_queries": {},
        }

    def _load_or_init(self) -> dict:
        base = self._default_skeleton()
        if self.feed_path.exists():
            try:
                loaded = json.loads(self.feed_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    for key in ("hourly_synced_at", "hourly_epoch", "daily_synced_at", "daily_epoch"):
                        if key in loaded:
                            base[key] = loaded[key]
                    for dict_key in ("weather", "mandi_prices", "learned_queries"):
                        if isinstance(loaded.get(dict_key), dict):
                            base[dict_key] = loaded[dict_key]
                    if isinstance(loaded.get("advisories"), dict):
                        for tid, val in loaded["advisories"].items():
                            if isinstance(val, dict):
                                base["advisories"][tid] = {**base["advisories"].get(tid, {}), **val}
                    return base
            except (OSError, ValueError):
                logger.warning("Could not parse existing live_feed.json; reinitializing")
        self._atomic_write(base)
        return base

    def _atomic_write(self, payload: dict) -> None:
        try:
            self.feed_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.feed_path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            tmp.replace(self.feed_path)
        except OSError as exc:
            logger.warning("Failed writing live_feed.json: %s", exc)

    def status(self) -> dict:
        adv = self._data.get("advisories") or {}
        synced_adv = sum(1 for v in adv.values() if isinstance(v, dict) and v.get("synced"))
        return {
            "path": str(self.feed_path),
            "hourly_synced_at": self._data.get("hourly_synced_at"),
            "daily_synced_at": self._data.get("daily_synced_at"),
            "weather_locations": len(self._data.get("weather") or {}),
            "mandi_entries": len(self._data.get("mandi_prices") or {}),
            "advisories_total": len(adv),
            "advisories_synced": synced_adv,
            "learned_queries": len(self._data.get("learned_queries") or {}),
        }

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._background_loop(), name="kisan_live_feed_sync")

    async def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None

    async def _background_loop(self) -> None:
        # Yield briefly so server startup finishes immediately without waiting on network I/O
        await asyncio.sleep(1.5)
        while True:
            try:
                now = int(time())
                if now - int(self._data.get("hourly_epoch") or 0) >= HOURLY_TTL_SECONDS:
                    await self.sync_hourly()
                if now - int(self._data.get("daily_epoch") or 0) >= DAILY_TTL_SECONDS:
                    await self.sync_daily()
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Background live_feed sync iteration failed")
            await asyncio.sleep(LOOP_CHECK_SECONDS)

    def _active_farmer_places_and_states(self) -> tuple[list[str], list[str]]:
        places = list(DEFAULT_WEATHER_HUBS)
        states = ["Maharashtra", "Punjab"]
        if not self.store:
            return places, states
        try:
            with self.store.connect() as db:
                rows = db.execute(
                    "SELECT profile FROM farmers WHERE is_guest = 0 ORDER BY rowid DESC LIMIT 20"
                ).fetchall()
            for row in rows:
                prof = json.loads(row["profile"] or "{}")
                st = (prof.get("state") or "").strip()
                dist = (prof.get("district") or prof.get("village") or "").strip()
                if st and st not in states:
                    states.append(st)
                if dist:
                    label = f"{dist}, {st}".strip(", ")
                    if label not in places:
                        places.insert(0, label)
        except Exception:
            pass
        return places[:12], states[:6]

    async def sync_hourly(self) -> None:
        if not self.tools:
            return
        async with self._lock:
            places, states = self._active_farmer_places_and_states()
            now = int(time())
            weather_map = dict(self._data.get("weather") or {})
            for place in places:
                key = _norm_place_key(place)
                existing = weather_map.get(key)
                if isinstance(existing, dict) and now - int(existing.get("fetched_at") or 0) < HOURLY_TTL_SECONDS:
                    continue
                try:
                    raw = await self.tools.run(
                        "get_weather",
                        json.dumps({"location": place, "days": 3}),
                        bypass_feed=True,
                    )
                    env = json.loads(raw)
                    if not env.get("error") and env.get("data"):
                        weather_map[key] = {
                            "place": place,
                            "fetched_at": int(time()),
                            "as_of_date": env.get("as_of_date") or _today_iso(),
                            "data": env["data"],
                        }
                except Exception as exc:
                    logger.debug("Hourly weather sync skipped %s: %s", place, exc)
                await asyncio.sleep(0.2)

            mandi_map = dict(self._data.get("mandi_prices") or {})
            if getattr(self.tools, "market_key", ""):
                pairs = list(DEFAULT_MANDI_PAIRS)
                for st in states:
                    for crop_name in ("Wheat", "Onion", "Tomato"):
                        if (st, crop_name) not in pairs:
                            pairs.append((st, crop_name))
                for st, crop_name in pairs[:14]:
                    mkey = f"{st.lower()}:{crop_name.lower()}"
                    existing = mandi_map.get(mkey)
                    if isinstance(existing, dict) and now - int(existing.get("fetched_at") or 0) < HOURLY_TTL_SECONDS:
                        continue
                    try:
                        raw = await self.tools.run(
                            "get_mandi_prices",
                            json.dumps({"crop": crop_name, "state": st}),
                            bypass_feed=True,
                        )
                        env = json.loads(raw)
                        if env.get("data"):
                            mandi_map[mkey] = {
                                "state": st,
                                "crop": crop_name,
                                "fetched_at": int(time()),
                                "as_of_date": env.get("as_of_date") or _today_iso(),
                                "source": env.get("source") or "data.gov.in AGMARKNET",
                                "stale_note": env.get("error"),
                                "data": env["data"][:5],
                                "mandi_insight": env.get("mandi_insight") or build_mandi_insight(
                                    crop_name, env["data"][:5], state=st, as_of_date=env.get("as_of_date")
                                ),
                            }
                    except Exception as exc:
                        logger.debug("Hourly mandi sync skipped %s/%s: %s", st, crop_name, exc)
                    await asyncio.sleep(0.25)

            self._data["weather"] = weather_map
            self._data["mandi_prices"] = mandi_map
            self._data["hourly_epoch"] = int(time())
            self._data["hourly_synced_at"] = _now_iso()
            self._atomic_write(self._data)
            logger.info(
                "Background hourly live_feed synced: weather=%d mandi=%d",
                len(weather_map),
                len(mandi_map),
            )

    async def sync_daily(self) -> None:
        if not self.tools or not getattr(self.tools, "tavily_key", ""):
            return
        async with self._lock:
            advisories = dict(self._data.get("advisories") or {})
            now = int(time())
            for spec in DAILY_TOPICS:
                tid = spec["id"]
                cur = advisories.get(tid) or {}
                if cur.get("synced") and now - int(cur.get("fetched_at") or 0) < DAILY_TTL_SECONDS:
                    continue
                try:
                    raw = await self.tools.run(
                        "web_search",
                        json.dumps({"query": spec["query"], "time_range": "year"}),
                        bypass_feed=True,
                    )
                    env = json.loads(raw)
                    hits = env.get("data") if isinstance(env.get("data"), list) else []
                    if not hits:
                        continue

                    # Pre-fetch up to 2 official .gov.in / .icar.org.in / .ac.in pages IN BACKGROUND
                    # so user chat never waits on slow government HTML/PDF downloads!
                    official_urls = [
                        h.get("url")
                        for h in hits
                        if isinstance(h, dict) and _is_official_url(h.get("url"))
                    ][:2]
                    excerpts = []
                    for url in official_urls:
                        try:
                            async with asyncio.timeout(7):
                                p_raw = await self.tools.run("read_page", json.dumps({"url": url}), bypass_feed=True)
                            p_env = json.loads(p_raw)
                            p_data = p_env.get("data") or {}
                            txt = (p_data.get("text") or "").strip()
                            if len(txt) >= 120:
                                excerpts.append({
                                    "title": (p_data.get("title") or url)[:160],
                                    "url": url,
                                    "excerpt": txt[:1100],
                                })
                        except Exception:
                            continue

                    live_sources = [
                        {
                            "title": (h.get("title") or h.get("url") or spec["title"])[:160],
                            "url": h.get("url"),
                            "date": h.get("date"),
                            "snippet": (h.get("snippet") or "")[:320],
                        }
                        for h in hits[:4]
                        if isinstance(h, dict) and h.get("url") and "tavily.com/" not in str(h.get("url"))
                    ]
                    seen_urls = set()
                    merged_sources = []
                    for s in [*spec["seed_sources"], *live_sources]:
                        u = s.get("url")
                        if u and u not in seen_urls:
                            seen_urls.add(u)
                            merged_sources.append(s)
                    live_sum = (env.get("summary") or "").strip()
                    combined_summary = (
                        f"{spec['seed_summary']} {live_sum}".strip()
                        if live_sum and live_sum not in spec["seed_summary"]
                        else spec["seed_summary"]
                    )
                    advisories[tid] = {
                        "id": tid,
                        "title": spec["title"],
                        "keywords": list(spec["keywords"]),
                        "summary": combined_summary[:1100],
                        "sources": merged_sources[:5],
                        "excerpts": excerpts,
                        "as_of_date": env.get("as_of_date") or _today_iso(),
                        "fetched_at": int(time()),
                        "synced": True,
                    }
                except Exception as exc:
                    logger.warning("Daily advisory sync skipped %s: %s", tid, exc)
                await asyncio.sleep(0.4)

            # Prune expired learned queries older than 3 days
            learned = {
                k: v
                for k, v in (self._data.get("learned_queries") or {}).items()
                if isinstance(v, dict) and now - int(v.get("fetched_at") or 0) < DAILY_TTL_SECONDS * 3
            }
            self._data["advisories"] = advisories
            self._data["learned_queries"] = learned
            self._data["daily_epoch"] = int(time())
            self._data["daily_synced_at"] = _now_iso()
            self._atomic_write(self._data)
            logger.info("Background daily live_feed synced: %d advisories", len(advisories))

    def get_cached_weather(self, place: str) -> dict | None:
        key = _norm_place_key(place)
        if not key:
            return None
        weather_map = self._data.get("weather") or {}
        entry = weather_map.get(key)
        if (not isinstance(entry, dict) or not entry.get("data")) and "," not in key:
            for k, cand in weather_map.items():
                if (k == key or k.startswith(f"{key},")) and isinstance(cand, dict) and cand.get("data"):
                    entry = cand
                    break
        if not isinstance(entry, dict) or not entry.get("data"):
            return None
        if int(time()) - int(entry.get("fetched_at") or 0) > HOURLY_TTL_SECONDS * 2:
            return None
        return {
            "data": entry["data"],
            "source": "Open-Meteo (pre-fetched JSON)",
            "as_of_date": entry.get("as_of_date") or _today_iso(),
            "error": None,
        }

    def save_weather_snapshot(self, place: str, env: dict) -> None:
        if not isinstance(env, dict) or env.get("error") or not env.get("data"):
            return
        key = _norm_place_key(place)
        if not key:
            return
        self._data.setdefault("weather", {})[key] = {
            "place": place,
            "fetched_at": int(time()),
            "as_of_date": env.get("as_of_date") or _today_iso(),
            "data": env["data"],
        }
        self._atomic_write(self._data)

    def get_cached_mandi(self, crop: str, state: str | None = None) -> dict | None:
        crop_key = resolve_crop_key((crop or "").strip().lower())
        agm_crop = CROP_REGISTRY[crop_key]["agmarknet"][0] if crop_key else (crop or "").strip()
        if not agm_crop:
            return None
        state_clean = canonical_state(state) if state else None
        mandi_map = self._data.get("mandi_prices") or {}
        if state_clean:
            entry = mandi_map.get(f"{state_clean.lower()}:{agm_crop.lower()}")
        else:
            entry = next(
                (
                    v for k, v in mandi_map.items()
                    if k.endswith(f":{agm_crop.lower()}") and isinstance(v, dict)
                ),
                None,
            )
        if not isinstance(entry, dict) or not entry.get("data"):
            return None
        if int(time()) - int(entry.get("fetched_at") or 0) > HOURLY_TTL_SECONDS * 2:
            return None
        insight = entry.get("mandi_insight") or build_mandi_insight(
            crop_key or agm_crop,
            entry["data"],
            state=entry.get("state"),
            as_of_date=entry.get("as_of_date"),
            is_stale=bool(entry.get("stale_note")),
        )
        out = {
            "data": entry["data"],
            "source": f"{entry.get('source') or 'data.gov.in AGMARKNET'} (pre-fetched JSON)",
            "as_of_date": entry.get("as_of_date") or _today_iso(),
            "error": entry.get("stale_note"),
        }
        if entry.get("summary"):
            out["summary"] = entry["summary"]
        if insight:
            out["mandi_insight"] = insight
        return out

    def save_mandi_snapshot(self, crop: str, state: str | None, env: dict) -> None:
        if not isinstance(env, dict) or not env.get("data"):
            return
        err = env.get("error")
        if err and not (isinstance(err, str) and err.startswith("stale_data")):
            return
        crop_key = resolve_crop_key((crop or "").strip().lower())
        agm_crop = CROP_REGISTRY[crop_key]["agmarknet"][0] if crop_key else (crop or "").strip()
        state_clean = canonical_state(state) if state else None
        if not agm_crop or not state_clean:
            return
        mkey = f"{state_clean.lower()}:{agm_crop.lower()}"
        self._data.setdefault("mandi_prices", {})[mkey] = {
            "state": state_clean,
            "crop": agm_crop,
            "fetched_at": int(time()),
            "as_of_date": env.get("as_of_date") or _today_iso(),
            "source": env.get("source") or "data.gov.in AGMARKNET",
            "stale_note": err,
            "summary": env.get("summary") or "",
            "data": env["data"][:5],
            "mandi_insight": env.get("mandi_insight"),
        }
        self._atomic_write(self._data)

    def search_cached_advisory(self, query: str) -> dict | None:
        """<1ms check against learned Tavily queries and pre-fetched daily .gov.in/ICAR advisories."""
        q_low = (query or "").strip().lower()
        q_tokens = _norm_tokens(query)
        if not q_tokens:
            return None
        now = int(time())

        # 1. Exact/near-exact match in learned Tavily queries (fresh within 24h)
        best_learned = None
        best_jaccard = 0.0
        for item in (self._data.get("learned_queries") or {}).values():
            if not isinstance(item, dict) or now - int(item.get("fetched_at") or 0) > DAILY_TTL_SECONDS:
                continue
            kset = set(item.get("keywords") or ())
            if not kset:
                continue
            inter = len(q_tokens & kset)
            if inter < 2:
                continue
            jaccard = inter / max(len(q_tokens | kset), 1)
            if jaccard > best_jaccard:
                best_learned, best_jaccard = item, jaccard
        if best_learned and best_jaccard >= 0.6:
            return {
                "data": list(best_learned.get("sources") or [])[:5],
                "summary": best_learned.get("summary") or "",
                "source": "Local Live Feed (cached search JSON)",
                "as_of_date": best_learned.get("as_of_date") or _today_iso(),
                "error": None,
            }

        # 2. Curated daily .gov.in / ICAR / PIB advisories (require strong >= 4 keyword score)
        best_adv = None
        best_score = 0
        for adv in (self._data.get("advisories") or {}).values():
            if not isinstance(adv, dict):
                continue
            sc = _keyword_score(q_low, q_tokens, adv.get("keywords") or ())
            if sc > best_score:
                best_adv, best_score = adv, sc
        if best_adv and best_score >= 4:
            spec_seed = next((t for t in DAILY_TOPICS if t["id"] == best_adv.get("id")), None)
            seed_sources = list(spec_seed["seed_sources"]) if spec_seed else []
            seed_summary = spec_seed["seed_summary"] if spec_seed else ""
            raw_sum = (best_adv.get("summary") or "").strip()
            full_summary = f"{seed_summary} {raw_sum}".strip() if (seed_summary and seed_summary not in raw_sum) else (raw_sum or seed_summary)
            seen_u = set()
            items = []
            for s in [*seed_sources, *(best_adv.get("sources") or [])]:
                if not isinstance(s, dict):
                    continue
                u = s.get("url") or ""
                if "tavily.com/" in u or (u and u in seen_u):
                    continue
                if u:
                    seen_u.add(u)
                if s.get("title") or u:
                    items.append({
                        "title": s.get("title") or best_adv.get("title") or "Official Advisory",
                        "url": u,
                        "snippet": s.get("snippet") or full_summary[:360],
                        "date": s.get("date") or best_adv.get("as_of_date"),
                    })
                if len(items) >= 4:
                    break
            for ex in (best_adv.get("excerpts") or [])[:2]:
                if isinstance(ex, dict) and ex.get("excerpt"):
                    items.append({
                        "title": ex.get("title") or "Official .gov.in Excerpt",
                        "url": ex.get("url") or "",
                        "snippet": (ex.get("excerpt") or "")[:600],
                        "date": best_adv.get("as_of_date"),
                    })
            return {
                "data": items,
                "summary": full_summary[:1100],
                "source": "Local Live Feed (.gov.in / ICAR pre-fetched JSON)",
                "as_of_date": best_adv.get("as_of_date") or _today_iso(),
                "error": None,
            }
        return None

    def save_learned_search(self, question: str, env: dict) -> None:
        """Store a newly run Tavily search into live_feed.json so future questions hit JSON in <1ms."""
        if not isinstance(env, dict) or env.get("error") or not env.get("data"):
            return
        tokens = sorted(_norm_tokens(question))
        if not tokens:
            return
        key = " ".join(tokens[:10])
        learned = self._data.setdefault("learned_queries", {})
        if len(learned) >= 100:
            oldest_k = min(learned, key=lambda k: int(learned[k].get("fetched_at") or 0))
            learned.pop(oldest_k, None)
        learned[key] = {
            "query": question[:180],
            "keywords": tokens[:12],
            "summary": env.get("summary") or "",
            "sources": env["data"][:5],
            "as_of_date": env.get("as_of_date") or _today_iso(),
            "fetched_at": int(time()),
        }
        self._atomic_write(self._data)
