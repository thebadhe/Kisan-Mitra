import asyncio
from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path

_DEFAULT_MODELS = Path(os.getenv("KISAN_MODEL_CACHE", ".models")).resolve()
os.environ.setdefault("HF_HOME", str(_DEFAULT_MODELS))
os.environ.setdefault("HF_HUB_CACHE", str(_DEFAULT_MODELS / "hub"))
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(_DEFAULT_MODELS / "hub"))
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .api import accounts, ask, chat, health, speech, workspace
from .config import AIError, AppSettings, Settings
from .conversation import ConversationEngine
from .db import AccountStore
from .llm.advisor import Advisor
from .llm.providers import LLMClient
from .offline.knowledge_service import LocalKnowledge
from .speech.stt import SpeechToText
from .speech.tts import TTSService
from .tools.background_sync import BackgroundFeedSync
from .tools.finale_tools import FinaleTools
from .tools.providers import LiveData
from .tools.public_http import PublicHTTP
from .tools.router import LiveChat

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.engine = None
    app.state.local_ai = None
    app.state.live_chat = None
    app.state.advisor = None
    app.state.llm_failures = 0
    app.state.finale_tools = None
    app.state.live_feed = None
    app.state.public_http = PublicHTTP()
    settings = AppSettings()
    app.state.settings = settings
    app.state.accounts = AccountStore(settings.db_path)
    app.state.mode = settings.mode
    app.state.tts = None
    app.state.stt = SpeechToText(
        Settings.from_env(),
        sarvam_key=settings.sarvam_key.get_secret_value(),
        hf_token=settings.hf_token.get_secret_value(),
        model_cache=settings.model_cache,
    )
    try:
        knowledge = LocalKnowledge()
        app.state.engine = ConversationEngine(knowledge, offline_live_fallback=not settings.live_tools)
    except (OSError, ValueError):
        logger.exception("Could not load the local knowledge base")
    else:
        if settings.live_tools:
            app.state.live_chat = LiveChat(LiveData(
                knowledge, app.state.local_ai, market_key=settings.market_key.get_secret_value().strip(),
                search_enabled=settings.web_search,
            ))
            groq_key = settings.groq_key.get_secret_value().strip()
            fallback_key = settings.effective_fallback_key
            if groq_key or fallback_key:
                app.state.advisor = Advisor(LLMClient(
                    groq_key, settings.llm_text_model, fallback_key, settings.llm_fallback_model,
                ))
            app.state.finale_tools = FinaleTools(
                app.state.accounts,
                app.state.public_http,
                tavily_key=settings.effective_search_key,
                market_key=settings.market_key.get_secret_value().strip(),
                mandi_max_age_days=settings.mandi_max_age_days,
            )
            app.state.live_feed = BackgroundFeedSync(
                settings.db_path.parent / "live_feed.json",
                store=app.state.accounts,
                tools=app.state.finale_tools,
            )
            app.state.finale_tools.live_feed = app.state.live_feed
    warmup_task = None
    preload_task = None
    try:
        app.state.tts = TTSService(
            sarvam_key=settings.sarvam_key.get_secret_value(),
            hf_token=settings.hf_token.get_secret_value(),
            model_cache=settings.model_cache,
            first_sentence_timeout=settings.tts_first_sentence_timeout,
            device=settings.tts_device,
        )
        if os.getenv("KISAN_SKIP_WARMUP") != "1":
            warmup_task = asyncio.create_task(app.state.stt.warmup())
            if settings.tts_device != "cpu":
                asyncio.create_task(app.state.tts.warmup())
            if app.state.live_feed:
                app.state.live_feed.start()
        yield
    finally:
        if warmup_task and not warmup_task.done():
            warmup_task.cancel()
        if app.state.live_feed:
            await app.state.live_feed.stop()
        await app.state.stt.close()
        if app.state.tts:
            await app.state.tts.close()
        if app.state.finale_tools:
            await app.state.finale_tools.close()
        await app.state.public_http.close()
        if app.state.advisor:
            await app.state.advisor.close()
        if app.state.live_chat:
            await app.state.live_chat.data.close()
        if app.state.local_ai:
            await app.state.local_ai.close()


app = FastAPI(title="Kisan Mitra", version="0.1.0", docs_url="/api/docs",
              redoc_url=None, openapi_url="/api/openapi.json", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in AppSettings().allowed_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(accounts.router)
app.include_router(ask.router)
app.include_router(workspace.router)
app.include_router(health.router)
app.include_router(chat.router)
app.include_router(speech.router)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, error: RequestValidationError):
    details = [{key: item[key] for key in ("loc", "msg", "type")} for item in error.errors()]
    return JSONResponse(status_code=422, content={"detail": details})


@app.exception_handler(AIError)
async def ai_error(_: Request, error: AIError):
    return JSONResponse(status_code=error.status, content={"detail": {"code": error.code}})


_FRONTEND_DIST = (Path(__file__).resolve().parents[2] / "frontend" / "dist").resolve()
if (_FRONTEND_DIST / "index.html").is_file():
    if (_FRONTEND_DIST / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=str(_FRONTEND_DIST / "assets")), name="frontend_assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail={"code": "not_found"})
        if full_path:
            candidate = (_FRONTEND_DIST / full_path).resolve()
            if candidate.is_relative_to(_FRONTEND_DIST) and candidate.is_file():
                return FileResponse(candidate)
        return FileResponse(_FRONTEND_DIST / "index.html")
