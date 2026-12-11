import asyncio

from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile

from ..auth.accounts import current_user
from ..config import AIError, MAX_AUDIO_BYTES
from ..llm.schemas import Language as AnyLanguage
from ..speech.audio import SUPPORTED_AUDIO, Transcription
from ..speech.tts import SpeechRequest, SynthesisUnavailable
from .dependencies import engine_for
from .models import Language
from .rate_limit import check_rate_limit

router = APIRouter(prefix="/api")


@router.post("/stt")
async def stt(request: Request, file: UploadFile = File(...), lang: AnyLanguage = Form("mr")):
    user = current_user(request)
    key = user["id"] if user else (request.client.host if request.client else "anon")
    check_rate_limit(f"stt:{key}", limit=30, window=60)
    stt_service = getattr(request.app.state, "stt", None)
    if not stt_service:
        raise HTTPException(503, detail={"code": "stt_unavailable", "message_key": "stt_unavailable", "message": "Voice recognition is unavailable."})
    data = await file.read(MAX_AUDIO_BYTES + 1)
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(413, detail={"code": "audio_too_large", "message_key": "audio_too_large", "message": "Audio file is too large."})
    if not data:
        raise HTTPException(422, detail={"code": "empty_audio", "message_key": "empty_audio", "message": "Audio file is empty."})
    try:
        return await stt_service.transcribe(data, lang)
    except AIError as exc:
        raise HTTPException(exc.status, detail={"code": exc.code, "message_key": exc.code, "message": exc.code}) from exc
    except Exception as exc:
        raise HTTPException(503, detail={"code": "stt_unavailable", "message_key": "stt_unavailable", "message": "Could not transcribe audio. Please type your question."}) from exc


@router.post("/tts", response_class=Response)
async def speak(body: SpeechRequest, request: Request):
    user = current_user(request)
    key = user["id"] if user else (request.client.host if request.client else "anon")
    check_rate_limit(f"tts:{key}", limit=40, window=60)
    tts = request.app.state.tts
    if tts is None:
        raise HTTPException(status_code=409, detail={"code": "tts_disabled"})
    try:
        result = await tts.synthesize(body)
        if isinstance(result, tuple):
            audio, media_type, engine = result
        else:
            audio, media_type, engine = result, "audio/mpeg", "gtts"
    except SynthesisUnavailable as exc:
        raise HTTPException(status_code=503, detail={"code": "tts_unavailable"}) from exc
    return Response(audio, media_type=media_type, headers={"Cache-Control": "no-store", "X-TTS-Engine": engine})


@router.post("/transcribe", response_model=Transcription, openapi_extra={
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
