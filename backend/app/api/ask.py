import asyncio
import json
import logging
from pathlib import Path
import re
import uuid

import httpx
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from ..auth.accounts import require_user
from ..auth.models import Profile
from ..llm.advisor import is_official_domain
from ..llm.normalize import build_speech, clean_answer_fields, clean_for_speech
from ..llm.providers import LLMProviderError
from ..llm.schemas import Answer, AnswerMode, AnswerOut, Language, Source, SpeechSegment, VisionObservation
from ..llm.vision import analyze_photo, detect_image_type
from ..schemes import offline_scheme_summary, resolve_scheme_card
from ..tools.finale_tools import tool_schemas
from ..tools.msp_reference import build_mandi_insight, resolve_crop_key
from .models import ChatRequest
from .rate_limit import check_rate_limit

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


def _first_sentences(text: str, limit: int = 220) -> str:
    cleaned = clean_for_speech(text)
    if len(cleaned) <= limit:
        return cleaned or "Could not prepare an answer."
    parts = re.split(r"(?<=[.।!?])\s+", cleaned)
    out = ""
    for p in parts:
        cand = f"{out} {p}".strip() if out else p
        if len(cand) > limit:
            break
        out = cand
    return out or cleaned[:limit]


def _build_answer_out(
    ans: Answer,
    sources: list[Source],
    tool_errors: list[str],
    tools_used: list[str],
    mode: AnswerMode,
    conv_id: int,
    msg_id: int = 0,
    observation: VisionObservation | None = None,
    image_url: str | None = None,
    mandi_insight: dict | None = None,
    scheme_card: dict | None = None,
) -> AnswerOut:
    cleaned = clean_answer_fields(ans)
    speech_dicts = build_speech(cleaned)
    spoken_text = " ".join(seg["text"] for seg in speech_dicts)
    return AnswerOut(
        **cleaned.model_dump(exclude={"source_refs"}),
        mode=mode,
        speech=[SpeechSegment(**s) for s in speech_dicts],
        spoken_text=spoken_text,
        sources=sources,
        tool_errors=tool_errors,
        tools_used=tools_used,
        observation=observation,
        image_url=image_url,
        mandi_insight=mandi_insight,
        scheme_card=scheme_card,
        conversation_id=conv_id,
        message_id=msg_id,
    )


def _plain_history_text(ans: Answer) -> str:
    parts = [ans.headline]
    if ans.explanation:
        parts.append(ans.explanation)
    parts.extend(ans.steps)
    if ans.question:
        parts.append(ans.question)
    return "\n".join(p for p in parts if p)


OFFLINE_WEATHER_HINTS = (
    "weather", "rain", "forecast", "temperature", "temp", "humidity",
    "हवामान", "पाऊस", "तापमान", "टेम्परेचर", "वेदर", "मौसम", "बारिश",
)
OFFLINE_MANDI_HINTS = (
    "mandi", "price", "rate", "bhav", "msp", "market",
    "बाजार", "भाव", "दर", "मंडी", "रेट", "हमीभाव", "कीमत", "दाम", "समर्थन मूल्य",
)
OFFLINE_CITY_ALIASES = {
    "delhi": "Delhi", "दिल्ली": "Delhi",
    "pune": "Pune, Maharashtra", "पुणे": "Pune, Maharashtra", "पुण्या": "Pune, Maharashtra",
    "mumbai": "Mumbai, Maharashtra", "मुंबई": "Mumbai, Maharashtra",
    "nashik": "Nashik, Maharashtra", "नाशिक": "Nashik, Maharashtra", "नाशका": "Nashik, Maharashtra", "नासिक": "Nashik, Maharashtra",
    "nagpur": "Nagpur, Maharashtra", "नागपूर": "Nagpur, Maharashtra", "नागपुर": "Nagpur, Maharashtra",
    "ludhiana": "Ludhiana, Punjab", "लुधियाना": "Ludhiana, Punjab",
    "lucknow": "Lucknow, Uttar Pradesh", "लखनऊ": "Lucknow, Uttar Pradesh",
    "bhopal": "Bhopal, Madhya Pradesh", "भोपाळ": "Bhopal, Madhya Pradesh", "भोपाल": "Bhopal, Madhya Pradesh",
    "jaipur": "Jaipur, Rajasthan", "जयपूर": "Jaipur, Rajasthan", "जयपुर": "Jaipur, Rajasthan",
    "bengaluru": "Bengaluru, Karnataka", "bangalore": "Bengaluru, Karnataka", "बेंगळुरू": "Bengaluru, Karnataka",
}


def _offline_feed_answer(
    request: Request,
    question: str,
    lang: str,
    profile: dict | None,
) -> tuple[Answer, list[Source], dict | None] | None:
    q_low = (question or "").strip().lower()
    feed = getattr(request.app.state, "live_feed", None)
    prof = profile or {}

    # 1. Offline cached weather lookup from live_feed.json
    if feed is not None and any(h in q_low for h in OFFLINE_WEATHER_HINTS):
        target_place = next((city for alias, city in OFFLINE_CITY_ALIASES.items() if alias in q_low), "")
        if not target_place:
            parts = [p for p in (prof.get("village"), prof.get("district"), prof.get("state")) if p]
            target_place = ", ".join(dict.fromkeys(parts))
        cached_w = feed.get_cached_weather(target_place) if target_place else None
        if cached_w and isinstance(cached_w.get("data"), dict):
            wdata = cached_w["data"]
            place_lbl = wdata.get("place") or target_place
            cur = wdata.get("current") or {}
            day0 = (wdata.get("days") or [{}])[0]
            temp = cur.get("temperature_2m")
            hum = cur.get("relative_humidity_2m")
            hi = day0.get("maximum")
            lo = day0.get("minimum")
            rain_p = day0.get("rain_probability", 0)
            as_of = cached_w.get("as_of_date") or ""
            if lang == "mr":
                hl = f"{place_lbl}: सध्याचे तापमान {temp} अंश सेल्सिअस (जतन केलेली माहिती)"
                exp = (
                    f"स्थानिकरीत्या जतन केलेल्या हवामान माहितीनुसार ({as_of}), {place_lbl} येथे आर्द्रता {hum} टक्के असून "
                    f"कमाल तापमान {hi} अंश सेल्सिअस, किमान {lo} अंश सेल्सिअस आणि पावसाची शक्यता {rain_p} टक्के आहे."
                )
            elif lang == "hi":
                hl = f"{place_lbl}: वर्तमान तापमान {temp} डिग्री सेल्सियस (सहेजा गया डेटा)"
                exp = (
                    f"स्थानीय सहेजे गए मौसम डेटा ({as_of}) के अनुसार, {place_lbl} में नमी {hum} प्रतिशत, "
                    f"अधिकतम तापमान {hi} डिग्री, न्यूनतम {lo} डिग्री और बारिश की संभावना {rain_p} प्रतिशत है।"
                )
            else:
                hl = f"{place_lbl}: {temp} degrees Celsius (saved local forecast)"
                exp = (
                    f"From your locally cached forecast ({as_of}), {place_lbl} has {hum} percent humidity, "
                    f"a high of {hi} degrees, a low of {lo} degrees, and {rain_p} percent rain probability."
                )
            src = Source(ref="S1", title="Open-Meteo (Offline Cache)", url="https://open-meteo.com", domain="open-meteo.com", date=as_of)
            return (
                Answer(kind="answer", headline=hl[:220], explanation=exp[:480], steps=[], language=lang),
                [src],
                None,
            )

    # 2. Offline cached Mandi + official PIB MSP lookup
    crop_key = resolve_crop_key(q_low)
    if crop_key and any(h in q_low for h in OFFLINE_MANDI_HINTS):
        state = (prof.get("state") or "").strip() or None
        cached_m = feed.get_cached_mandi(crop_key, state) if feed is not None else None
        insight = (cached_m or {}).get("mandi_insight") or build_mandi_insight(crop_key, [], state=state)
        if insight:
            crop_lbl = insight.get("crop") or crop_key.title()
            modal = insight.get("latest_modal_inr")
            mkt = insight.get("latest_market") or state or "Mandi"
            msp = insight.get("msp_inr")
            season = insight.get("msp_season") or ""
            if lang == "mr":
                hl = (
                    f"{crop_lbl}: मंडी दर {modal} रुपये प्रति क्विंटल"
                    if modal
                    else f"{crop_lbl}: शासकीय हमीभाव {msp} रुपये प्रति क्विंटल"
                )
                parts = []
                if modal:
                    parts.append(f"जतन केलेल्या बाजार नोंदीनुसार {mkt} येथे {crop_lbl} चा सरासरी दर {modal} रुपये प्रति क्विंटल आहे.")
                if msp:
                    parts.append(f"केंद्र सरकारचा अधिकृत हमीभाव ({season}) {msp} रुपये प्रति क्विंटल निश्चित आहे.")
                exp = " ".join(parts)
            elif lang == "hi":
                hl = (
                    f"{crop_lbl}: मंडी भाव {modal} रुपये प्रति क्विंटल"
                    if modal
                    else f"{crop_lbl}: सरकारी एमएसपी {msp} रुपये प्रति क्विंटल"
                )
                parts = []
                if modal:
                    parts.append(f"सहेजे गए मंडी रिकॉर्ड के अनुसार {mkt} में {crop_lbl} का मॉडल भाव {modal} रुपये प्रति क्विंटल है।")
                if msp:
                    parts.append(f"केंद्र सरकार का आधिकारिक समर्थन मूल्य ({season}) {msp} रुपये प्रति क्विंटल है।")
                exp = " ".join(parts)
            else:
                hl = (
                    f"{crop_lbl}: {modal} rupees per quintal in {mkt}"
                    if modal
                    else f"{crop_lbl}: Official MSP {msp} rupees per quintal"
                )
                parts = []
                if modal:
                    parts.append(f"Locally cached market records show a modal price of {modal} rupees per quintal in {mkt}.")
                if msp:
                    parts.append(f"The official Government of India MSP ({season}) is {msp} rupees per quintal.")
                exp = " ".join(parts)
            srcs = [Source(ref="S1", title="PIB CCEA Official MSP (Offline Reference)", url="https://pib.gov.in", domain="pib.gov.in", official=True)] if msp else []
            return (
                Answer(kind="answer", headline=hl[:220], explanation=exp[:480] or None, steps=[], language=lang),
                srcs,
                insight,
            )

    # 3. Offline curated Government Scheme & Form-Filling lookup
    scheme_hit = offline_scheme_summary(question, lang, prof)
    if scheme_hit:
        domain, official = is_official_domain(scheme_hit["url"])
        src = Source(
            ref="S1",
            title=scheme_hit["title"],
            url=scheme_hit["url"],
            domain=domain,
            date=scheme_hit["date"],
            official=official,
        )
        ans = clean_answer_fields(
            Answer(
                kind="advice",
                headline=scheme_hit["headline"],
                explanation=scheme_hit["explanation"],
                steps=scheme_hit["steps"],
                context_note=scheme_hit["context_note"],
                language=lang,
            )
        )
        return ans, [src], None

    return None


async def _offline_answer(
    request: Request,
    user_id: str,
    conv_id: int,
    question: str,
    voice_lang: Language,
    profile: dict | None = None,
) -> tuple[Answer, list[Source], list[str], list[str], dict | None]:
    lang = voice_lang if voice_lang in {"mr", "hi", "en"} else "en"
    feed_hit = _offline_feed_answer(request, question, lang, profile)
    if feed_hit is not None:
        ans_f, srcs_f, insight_f = feed_hit
        return ans_f, srcs_f, [], ["offline_fallback"], insight_f

    engine = request.app.state.engine
    if engine is None:
        raise HTTPException(
            503,
            detail={"code": "llm_unavailable", "message_key": "llm_unavailable", "message": "AI advisor is unavailable."},
        )
    res = await run_in_threadpool(
        engine.chat,
        ChatRequest(session_id=f"offline_{user_id}_{conv_id}", language=lang, message=question),
    )
    lines = [ln.lstrip("-•*0123456789. ").strip() for ln in res.answer.splitlines() if ln.strip()]
    first_line = clean_for_speech(lines[0] if lines else res.answer)
    headline = _first_sentences(first_line, 180)
    remainder = first_line[len(headline):].strip(" .।")
    explanation = remainder[:460] if len(remainder) >= 20 else None
    steps = [clean_for_speech(ln)[:140] for ln in lines[1:5]] if len(lines) > 1 else []
    ans = Answer(
        kind="answer",
        headline=headline,
        explanation=explanation,
        steps=steps,
        question=None,
        source_refs=[],
        needs_expert=(res.intent == "unsafe"),
        language=lang,
    )
    return ans, [], [], ["offline_fallback"], None


async def _prepare_ask(request: Request, text: str, image: UploadFile | None):
    user = require_user(request)
    check_rate_limit(f"ask:{user['id']}", limit=25, window=60)
    question = text.strip()
    if not question and image is None:
        raise HTTPException(
            422,
            detail={"code": "empty_question", "message_key": "empty_question", "message": "Enter a question or attach a photo."},
        )
    if not question:
        question = "Please inspect this crop photo and advise."

    advisor = request.app.state.advisor
    tools = request.app.state.finale_tools
    settings = request.app.state.settings
    raw_image = None
    image_mime = None
    image_path = None
    if image is not None:
        max_bytes = settings.max_upload_mb * 1024 * 1024
        raw_image = await image.read(max_bytes + 1)
        if len(raw_image) > max_bytes:
            raise HTTPException(
                413,
                detail={"code": "image_too_large", "message_key": "image_too_large", "message": f"Image exceeds {settings.max_upload_mb} MB."},
            )
        detected = detect_image_type(raw_image)
        if not detected:
            raise HTTPException(
                415,
                detail={"code": "unsupported_image", "message_key": "unsupported_image", "message": "Only JPEG, PNG, and WebP images are supported."},
            )
        ext, image_mime = detected
        uploads_dir = settings.db_path.parent / "uploads"
        uploads_dir.mkdir(parents=True, exist_ok=True)
        image_path = str(uploads_dir / f"{uuid.uuid4().hex}.{ext}")
        await run_in_threadpool(lambda: open(image_path, "wb").write(raw_image))

    return user, question, raw_image, image_mime, image_path, advisor, tools


NON_PLANT_PHOTO_COPY = {
    "mr": {
        "headline": "हा खऱ्या पिकाचा स्पष्ट फोटो नाही — कृपया बाधित पानाचा जवळून फोटो जोडा",
        "explanation": "फोटो तपासणीत कोणतेही खरे पीक किंवा रोगाची स्पष्ट लक्षणे आढळली नाहीत{issues_clause}. चुकीचा सल्ला किंवा फवारणी टाळण्यासाठी आम्ही अंदाजाने रोगनिदान करत नाही.",
        "steps": [
            "दिवसाच्या उजेडात बाधित पानाचा, खोडाचा किंवा फळाचा जवळून स्पष्ट फोटो काढा.",
            "किंवा पिकाचे नाव आणि शेतात दिसणारी लक्षणे आवाजाने किंवा टाइप करून सांगा.",
        ],
        "question": "आपण कोणत्या पिकावरील समस्येबद्दल जाणून घेऊ इच्छिता?",
    },
    "hi": {
        "headline": "यह असली फसल की साफ फोटो नहीं है — कृपया प्रभावित पत्ती की पास से फोटो जोड़ें",
        "explanation": "फोटो जांच में कोई असली फसल या रोग के स्पष्ट लक्षण नहीं दिखे{issues_clause}। गलत सलाह या छिड़काव से बचने के लिए हम बिना साफ फोटो के अंदाजे से रोग निदान नहीं करते।",
        "steps": [
            "दिन की रोशनी में प्रभावित पत्ती, तने या फल की पास से साफ फोटो लें।",
            "या फसल का नाम और खेत में दिख रहे लक्षण बोलकर या लिखकर बताएं।",
        ],
        "question": "आप किस फसल की समस्या के बारे में जानना चाहते हैं?",
    },
    "en": {
        "headline": "No clear crop detected in this image — please attach a close-up plant photo",
        "explanation": "Visual inspection did not find a real crop or clear disease symptoms{issues_clause}. To prevent unsafe advice, Kisan Mitra does not guess crop diseases from unclear or non-plant images.",
        "steps": [
            "Take a close-up photo of the affected leaf, stem, or fruit in natural daylight.",
            "Or tell us the crop name and visible symptoms by voice or text.",
        ],
        "question": "Which crop problem would you like help with?",
    },
}


def _build_unusable_photo_answer(obs_model: VisionObservation | None, voice_lang: Language) -> Answer:
    lang_key = voice_lang if voice_lang in NON_PLANT_PHOTO_COPY else "en"
    tpl = NON_PLANT_PHOTO_COPY[lang_key]
    issues = [i.strip() for i in (obs_model.photo_quality_issues if obs_model else []) if i and i.strip()]
    issues_clause = f" ({', '.join(issues[:2])})" if issues else ""
    out_lang: Language = voice_lang if voice_lang in {"mr", "hi", "en"} else "en"
    return Answer(
        kind="clarify",
        headline=tpl["headline"][:220],
        explanation=tpl["explanation"].format(issues_clause=issues_clause)[:480],
        steps=list(tpl["steps"]),
        question=tpl["question"],
        language=out_lang,
    )


async def _run_with_fallback(
    request: Request,
    user,
    conv_id: int,
    question: str,
    voice_lang: Language,
    mode: AnswerMode,
    profile: dict,
    history: list[dict],
    raw_image: bytes | None,
    image_mime: str | None,
    advisor,
    tools,
    on_tool=None,
) -> tuple[Answer, list[Source], list[str], list[str], VisionObservation | None, dict | None]:
    if not advisor or not tools:
        ans, srcs, errs, used, offline_insight = await _offline_answer(request, user["id"], conv_id, question, voice_lang, profile=profile)
        return ans, srcs, errs, used, None, offline_insight, resolve_scheme_card(question, None, ans.language, user, profile)

    obs_model: VisionObservation | None = None
    observation = None
    if raw_image is not None and image_mime:
        if on_tool:
            await on_tool("analyze_photo", "started")
        try:
            obs_model = await analyze_photo(
                advisor.client,
                request.app.state.settings.llm_vision_model,
                raw_image,
                image_mime,
                voice_lang=voice_lang,
            )
        finally:
            if on_tool:
                await on_tool("analyze_photo", "finished")

        has_real_plant_signal = obs_model is not None and bool(
            obs_model.crop
            or obs_model.possible_causes
            or (obs_model.visible_symptoms and not obs_model.photo_quality_issues)
        )
        if not has_real_plant_signal:
            if obs_model is not None and obs_model.photo_quality_issues:
                obs_model = obs_model.model_copy(update={"visible_symptoms": []})
            return _build_unusable_photo_answer(obs_model, voice_lang), [], [], ["analyze_photo"], obs_model, None, None
        observation = obs_model.model_dump()

    meta: dict = {}
    try:
        ans, sources, tool_errors, used = await advisor.run(
            question,
            voice_lang=voice_lang,
            profile=profile,
            farmer_name=user["name"] if "name" in user.keys() else None,
            mode=mode,
            history=history,
            observation=observation,
            tools=tool_schemas(),
            run_tool=lambda name, raw: tools.run(name, raw, farmer_id=user["id"], profile=profile),
            on_tool=on_tool,
            out_meta=meta,
        )
        if obs_model is not None and "analyze_photo" not in used:
            used = ["analyze_photo", *used]
        request.app.state.llm_failures = 0
        scheme_card = resolve_scheme_card(question, meta.get("scheme_id"), ans.language, user, profile)
        return ans, sources, tool_errors, used, obs_model, meta.get("mandi_insight"), scheme_card
    except (LLMProviderError, TimeoutError, httpx.HTTPError) as exc:
        logger.warning("Advisor failed (%s: %s); falling back to offline engine", type(exc).__name__, exc)
        request.app.state.llm_failures = getattr(request.app.state, "llm_failures", 0) + 1
        ans, srcs, errs, used, offline_insight = await _offline_answer(request, user["id"], conv_id, question, voice_lang, profile=profile)
        return ans, srcs, errs, used, obs_model, offline_insight, resolve_scheme_card(question, None, ans.language, user, profile)


@router.post("/ask", response_model=AnswerOut)
async def ask(
    request: Request,
    text: str = Form(""),
    voice_lang: Language = Form("en"),
    conversation_id: int | None = Form(None),
    detail: bool = Form(False),
    image: UploadFile | None = File(None),
):
    mode: AnswerMode = "detail" if detail else "normal"
    user, question, raw_image, image_mime, image_path, advisor, tools = await _prepare_ask(request, text, image)
    image_url = f"/api/uploads/{Path(image_path).name}" if image_path else None
    store = request.app.state.accounts
    profile = Profile.model_validate_json(user["profile"]).model_dump()
    conv_id = await run_in_threadpool(store.ensure_conversation, user["id"], conversation_id, question)
    history = await run_in_threadpool(store.recent_history, conv_id, 6)

    ans, sources, tool_errors, used, obs_model, mandi_insight, scheme_card = await _run_with_fallback(
        request, user, conv_id, question, voice_lang, mode, profile, history, raw_image, image_mime, advisor, tools,
    )

    await run_in_threadpool(store.add_message, conv_id, "user", question, voice_lang, image_path)
    out = _build_answer_out(
        ans, sources, tool_errors, used, mode, conv_id, 0,
        observation=obs_model, image_url=image_url, mandi_insight=mandi_insight, scheme_card=scheme_card,
    )
    msg_id = await run_in_threadpool(
        store.add_message, conv_id, "assistant", _plain_history_text(ans), ans.language, None, out.model_dump_json()
    )
    return out.model_copy(update={"message_id": msg_id})


def _sse(event: str, data: dict | str) -> str:
    payload = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {payload}\n\n"


@router.post("/ask/stream")
async def ask_stream(
    request: Request,
    text: str = Form(""),
    voice_lang: Language = Form("en"),
    conversation_id: int | None = Form(None),
    detail: bool = Form(False),
    image: UploadFile | None = File(None),
):
    mode: AnswerMode = "detail" if detail else "normal"
    user, question, raw_image, image_mime, image_path, advisor, tools = await _prepare_ask(request, text, image)
    image_url = f"/api/uploads/{Path(image_path).name}" if image_path else None
    store = request.app.state.accounts
    profile = Profile.model_validate_json(user["profile"]).model_dump()
    conv_id = await run_in_threadpool(store.ensure_conversation, user["id"], conversation_id, question)
    history = await run_in_threadpool(store.recent_history, conv_id, 6)

    queue: asyncio.Queue[str | None] = asyncio.Queue()

    async def on_tool(name: str, stage: str):
        await queue.put(_sse("status", {"tool": name, "stage": stage, "label_key": f"tool_{name}"}))

    async def worker():
        try:
            ans, sources, tool_errors, used, obs_model, mandi_insight, scheme_card = await _run_with_fallback(
                request, user, conv_id, question, voice_lang, mode, profile, history,
                raw_image, image_mime, advisor, tools, on_tool=on_tool,
            )
            await run_in_threadpool(store.add_message, conv_id, "user", question, voice_lang, image_path)
            out = _build_answer_out(
                ans, sources, tool_errors, used, mode, conv_id, 0,
                observation=obs_model, image_url=image_url, mandi_insight=mandi_insight, scheme_card=scheme_card,
            )
            msg_id = await run_in_threadpool(
                store.add_message, conv_id, "assistant", _plain_history_text(ans), ans.language, None, out.model_dump_json()
            )
            await queue.put(_sse("answer", out.model_copy(update={"message_id": msg_id}).model_dump_json()))
        except Exception:
            logger.exception("ask_stream worker failed")
            await queue.put(_sse("error", {"code": "ask_failed", "message_key": "ask_failed", "message": "Could not prepare an answer right now."}))
        finally:
            await queue.put(None)

    async def stream():
        task = asyncio.create_task(worker())
        try:
            while True:
                item = await queue.get()
                if item is None:
                    break
                yield item
        finally:
            if not task.done():
                task.cancel()

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
