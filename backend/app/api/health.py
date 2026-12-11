from time import perf_counter

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from ..llm.advisor import MODEL as ADVISOR_MODEL
from .models import LANGUAGES

router = APIRouter(prefix="/api")


def _component(status: str, start: float, error: str | None = None) -> dict:
    data = {"status": status, "ms": round((perf_counter() - start) * 1000, 1)}
    if error:
        data["error"] = error
    return data


@router.get("/health")
def health(request: Request):
    t0 = perf_counter()
    knowledge = request.app.state.engine is not None
    database = request.app.state.accounts.available()
    healthy = knowledge and database
    settings = request.app.state.settings
    ai = request.app.state.local_ai
    live = request.app.state.live_chat
    stt = getattr(request.app.state, "stt", None)
    tts = request.app.state.tts
    stt_err = getattr(stt, "load_error", None)
    tts_err = getattr(tts, "load_error", None)
    feed = getattr(request.app.state, "live_feed", None)
    llm_status = "ok" if (request.app.state.advisor and getattr(request.app.state, "llm_failures", 0) < 2) else (
        "degraded" if (request.app.state.advisor or settings.effective_fallback_key) else "down"
    )
    components = {
        "llm": _component(llm_status, t0),
        "search": _component("ok" if (settings.effective_search_key or (live and live.data.search_enabled)) else "down", t0),
        "mandi": _component("ok" if settings.market_key.get_secret_value().strip() else "degraded", t0),
        "live_feed": _component("ok" if feed else "down", t0),
        "stt_local": _component("degraded" if stt_err else ("ok" if stt else "down"), t0, stt_err),
        "tts_local": _component("degraded" if tts_err else ("ok" if (settings.sarvam_key.get_secret_value().strip() or tts) else "down"), t0, tts_err),
    }
    payload = {
        "status": "ok" if healthy else "degraded",
        "knowledge_available": knowledge,
        "database_available": database,
        "components": components,
    }
    return JSONResponse(payload, status_code=200 if healthy else 503)


@router.get("/languages")
def languages():
    return [{"code": code, **metadata} for code, metadata in LANGUAGES.items()]


@router.get("/capabilities")
def capabilities(request: Request):
    ai = request.app.state.local_ai
    live = request.app.state.live_chat
    tts = request.app.state.tts
    return {
        "mode": request.app.state.mode,
        "online_advisor": ADVISOR_MODEL if request.app.state.advisor else None,
        "providers": {
            "speech_recognition": "local-language-specific" if ai else "browser-web-speech",
            "retrieval": "multilingual-minilm" if ai else "keyword",
            "generation": "qwen-grounded" if ai else "knowledge-rules",
            "speech_synthesis": "gtts" if tts else "browser-speech-synthesis",
        },
        "ai_timeout_seconds": ai.settings.timeout if ai else None,
        "speech_recognition_by_language": ai.speech_providers if ai else None,
        "local_knowledge": request.app.state.engine is not None,
        "general_ai_answers": ai is not None,
        "session_context": True,
        "speech_recognition": "audio_upload" if ai else "browser_dependent",
        "speech_synthesis": "internet_dependent" if tts else "browser_and_language_voice_dependent",
        "live_weather": bool(live),
        "live_market_prices": bool(live and live.data.market_key),
        "web_search": bool(live and live.data.search_enabled),
        "expert_verified_advice": False,
    }


@router.get("/tools")
def tool_catalog(request: Request):
    live = request.app.state.live_chat
    return {"enabled": bool(live), "tools": live.registry.describe() if live else []}


@router.get("/feed/status")
def feed_status(request: Request):
    feed = getattr(request.app.state, "live_feed", None)
    return feed.status() if feed else {"enabled": False}
