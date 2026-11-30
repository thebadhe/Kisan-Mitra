import asyncio
import logging
import os
from contextlib import asynccontextmanager
from threading import Event

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response

from .ai.config import AIError, MAX_AUDIO_BYTES, Settings
from .ai.audio import SUPPORTED_AUDIO, Transcription

from .conversation import ConversationEngine
from .knowledge_service import LocalKnowledge
from .tools.providers import LiveData
from .tools.router import LiveChat
from .schemas import ChatRequest, ChatResponse, LANGUAGES, Language, SessionRequest
from .services.tts import GoogleSpeech, SpeechRequest, SynthesisUnavailable

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.engine = None
    app.state.local_ai = None
    app.state.live_chat = None
    mode = os.getenv("KISAN_MODE", "default")
    if mode not in {"default", "ai"}:
        raise ValueError("KISAN_MODE must be default or ai")
    app.state.mode = mode
    speech_provider = os.getenv("KISAN_TTS_PROVIDER", "gtts")
    if speech_provider not in {"auto", "browser", "gtts"}:
        raise ValueError("KISAN_TTS_PROVIDER must be auto, browser or gtts")
    app.state.tts = None
    live_enabled = os.getenv("KISAN_LIVE_TOOLS", "1") == "1"
    try:
        knowledge = LocalKnowledge()
        app.state.engine = ConversationEngine(knowledge, offline_live_fallback=not live_enabled)
    except (OSError, ValueError):
        logger.exception("Could not load the local knowledge base")
    else:
        if mode == "ai":
            from .ai.runtime import LocalAI

            app.state.local_ai = LocalAI(Settings.from_env(), knowledge)
        if live_enabled:
            app.state.live_chat = LiveChat(LiveData(
                knowledge, app.state.local_ai, market_key=os.getenv("DATA_GOV_IN_API_KEY", "").strip(),
                search_enabled=os.getenv("KISAN_WEB_SEARCH", "1") == "1",
            ))
    try:
        if speech_provider in {"gtts", "auto"}:
            app.state.tts = GoogleSpeech()
        yield
    finally:
        if app.state.tts:
            await app.state.tts.close()
        if app.state.live_chat:
            await app.state.live_chat.data.close()
        if app.state.local_ai:
            await app.state.local_ai.close()


app = FastAPI(title="Kisan Mitra", version="0.1.0", docs_url="/api/docs",
              redoc_url=None, openapi_url="/api/openapi.json", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, error: RequestValidationError):
    details = [{key: item[key] for key in ("loc", "msg", "type")} for item in error.errors()]
    return JSONResponse(status_code=422, content={"detail": details})


@app.exception_handler(AIError)
async def ai_error(_: Request, error: AIError):
    return JSONResponse(status_code=error.status, content={"detail": {"code": error.code}})


@app.get("/api/health")
def health(request: Request):
    healthy = request.app.state.engine is not None
    payload = {"status": "ok" if healthy else "degraded", "knowledge_available": healthy}
    return JSONResponse(payload, status_code=200 if healthy else 503)


@app.get("/api/languages")
def languages():
    return [{"code": code, **metadata} for code, metadata in LANGUAGES.items()]


@app.get("/api/capabilities")
def capabilities(request: Request):
    ai = request.app.state.local_ai
    live = request.app.state.live_chat
    tts = request.app.state.tts
    return {
        "mode": request.app.state.mode,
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


@app.post("/api/tts", response_class=Response, responses={200: {"content": {"audio/mpeg": {}}}})
async def speak(body: SpeechRequest, request: Request):
    tts = request.app.state.tts
    if tts is None:
        raise HTTPException(status_code=409, detail={"code": "tts_disabled"})
    try:
        audio = await tts.synthesize(body)
    except SynthesisUnavailable as exc:
        raise HTTPException(status_code=503, detail={"code": "tts_unavailable"}) from exc
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


def engine_for(request: Request) -> ConversationEngine:
    engine = request.app.state.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Local knowledge is unavailable")
    return engine


@app.get("/api/tools")
def tool_catalog(request: Request):
    live = request.app.state.live_chat
    return {"enabled": bool(live), "tools": live.registry.describe() if live else []}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, request: Request):
    engine = engine_for(request)
    ai = request.app.state.local_ai
    live = request.app.state.live_chat
    if live:
        external = await live.route(body)
        if external:
            return external
    if not ai:
        reply = engine.chat(body)
        return await live.after_local(body, reply) if live else reply

    async with ai.reserve():
        cancelled = Event()
        try:
            reply = await ai.run(engine.chat, body, ai.answers.answer, cancelled.is_set)
        except (AIError, asyncio.CancelledError):
            cancelled.set()
            raise
    return await live.after_local(body, reply, ai) if live else reply


@app.post("/api/transcribe", response_model=Transcription, openapi_extra={
    "requestBody": {"required": True, "content": {
        media_type: {"schema": {"type": "string", "format": "binary"}}
        for media_type in sorted(SUPPORTED_AUDIO)
    }},
})
async def transcribe(request: Request, language: Language = "mr"):
    engine_for(request)
    ai = request.app.state.local_ai
    if not ai:
        raise AIError("transcription_disabled", 409)
    media_type = request.headers.get("content-type", "").split(";", 1)[0].lower().strip()
    if media_type not in SUPPORTED_AUDIO:
        raise AIError("unsupported_audio", 415)
    length = request.headers.get("content-length", "")
    if length.isdigit() and int(length) > MAX_AUDIO_BYTES:
        raise AIError("audio_too_large", 413)
    async with ai.reserve():
        data = bytearray()
        try:
            async with asyncio.timeout(min(ai.settings.timeout, 30)):
                async for chunk in request.stream():
                    if len(data) + len(chunk) > MAX_AUDIO_BYTES:
                        raise AIError("audio_too_large", 413)
                    data.extend(chunk)
        except TimeoutError as exc:
            raise AIError("ai_timeout", 504) from exc
        if not data:
            raise AIError("empty_audio", 422)
        return await ai.run(ai.transcribe, bytes(data), language)


@app.post("/api/session/reset")
async def reset(body: SessionRequest, request: Request):
    engine_for(request).reset(body.session_id)
    if request.app.state.live_chat:
        request.app.state.live_chat.reset(body.session_id)
    return {"session_id": body.session_id, "cleared": True}
