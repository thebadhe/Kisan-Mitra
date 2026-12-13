import asyncio
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from ..auth.accounts import require_user
from ..auth.models import Profile
from ..india_states import STATE_CAPITALS
from ..llm.normalize import build_speech, clean_text
from ..llm.schemas import Answer, Source
from ..schemes import build_prefill, localized_schemes

router = APIRouter(prefix="/api")
INDIA_TZ = timezone(timedelta(hours=5, minutes=30))


class ReminderIn(BaseModel):
    text: str = Field(min_length=2, max_length=240)
    due_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class ReminderPatch(BaseModel):
    done: bool


@router.get("/conversations")
def list_conversations(request: Request):
    user = require_user(request)
    return request.app.state.accounts.list_conversations(user["id"])


def normalize_stored_answer(raw_json: str) -> dict:
    data = json.loads(raw_json)
    if "display_answer" in data and "headline" not in data:
        disp = clean_text(data.get("display_answer") or "")
        first_sent = re.split(r"(?<=[.।!?])\s+", disp)[0] if disp else ""
        headline = (first_sent or disp or "Answer")[:220]
        steps = [clean_text(s)[:140] for s in (data.get("steps") or []) if clean_text(s)][:4]
        sources = data.get("sources") or []
        kind = "answer" if (not steps and not sources) else "advice"
        ans = Answer(
            kind=kind,
            headline=headline,
            steps=steps,
            question=None,
            context_note=clean_text(data["weather_tip"])[:160] if data.get("weather_tip") else None,
            follow_ups=[clean_text(f)[:40] for f in (data.get("follow_ups") or []) if clean_text(f)][:3],
            needs_expert=bool(data.get("needs_expert", False)),
            language=data.get("language") or "mr",
        )
        speech = build_speech(ans)
        return {
            **ans.model_dump(exclude={"source_refs"}),
            "mode": "normal",
            "speech": speech,
            "spoken_text": " ".join(seg["text"] for seg in speech),
            "sources": [Source(title=s.get("title", ""), url=s.get("url"), date=s.get("date")).model_dump() for s in sources if isinstance(s, dict)],
            "tool_errors": [],
            "tools_used": data.get("tools_used") or [],
            "conversation_id": data.get("conversation_id", 0),
            "message_id": data.get("message_id", 0),
        }
    if "headline" in data and "speech" not in data:
        class _Obj:
            headline = data.get("headline", "")
            explanation = data.get("explanation")
            steps = data.get("steps") or []
            context_note = data.get("context_note")
            question = data.get("question")
        speech = build_speech(_Obj)
        data["speech"] = speech
        data["spoken_text"] = " ".join(seg["text"] for seg in speech)
    return data


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: int, request: Request):
    user = require_user(request)
    rows = request.app.state.accounts.get_conversation(user["id"], conversation_id)
    if rows is None:
        raise HTTPException(404, detail={"code": "not_found", "message_key": "not_found", "message": "Conversation not found."})
    for r in rows:
        raw_img = r.pop("image_path", None)
        if raw_img:
            r["image_url"] = f"/api/uploads/{Path(raw_img).name}"
        if r.get("answer_json"):
            r["answer"] = normalize_stored_answer(r.pop("answer_json"))
        else:
            r.pop("answer_json", None)
    return rows


UPLOAD_FILENAME_RE = re.compile(r"^[0-9a-f]{32}\.(jpg|png|webp)$")
UPLOAD_MIMES = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}


@router.get("/uploads/{filename}")
def get_uploaded_photo(filename: str, request: Request):
    user = require_user(request)
    if not UPLOAD_FILENAME_RE.fullmatch(filename):
        raise HTTPException(404, detail={"code": "not_found", "message": "Photo not found."})
    if not request.app.state.accounts.owns_uploaded_image(user["id"], filename):
        raise HTTPException(404, detail={"code": "not_found", "message": "Photo not found."})
    uploads_dir = (request.app.state.settings.db_path.parent / "uploads").resolve()
    target = (uploads_dir / filename).resolve()
    if target.parent != uploads_dir or not target.is_file():
        raise HTTPException(404, detail={"code": "not_found", "message": "Photo not found."})
    ext = filename.rsplit(".", 1)[-1]
    return FileResponse(target, media_type=UPLOAD_MIMES.get(ext, "image/jpeg"))


@router.delete("/conversations")
def delete_conversations(request: Request):
    user = require_user(request)
    request.app.state.accounts.delete_conversations(user["id"])
    return {"ok": True}


@router.get("/reminders")
def list_reminders(request: Request):
    user = require_user(request)
    return request.app.state.accounts.list_reminders(user["id"])


@router.post("/reminders", status_code=201)
def create_reminder(body: ReminderIn, request: Request):
    user = require_user(request)
    due = datetime.strptime(body.due_date, "%Y-%m-%d").date()
    if due < datetime.now(INDIA_TZ).date():
        raise HTTPException(422, detail={"code": "past_date", "message_key": "past_date", "message": "Due date cannot be in the past."})
    return request.app.state.accounts.create_reminder(user["id"], body.text, body.due_date)


@router.patch("/reminders/{reminder_id}")
def update_reminder(reminder_id: int, body: ReminderPatch, request: Request):
    user = require_user(request)
    row = request.app.state.accounts.update_reminder(user["id"], reminder_id, body.done)
    if not row:
        raise HTTPException(404, detail={"code": "not_found", "message_key": "not_found", "message": "Reminder not found."})
    return row


@router.get("/schemes")
def list_schemes(request: Request, lang: str = "en"):
    user = require_user(request)
    profile = Profile.model_validate_json(user["profile"]).model_dump()
    lang = lang if lang in ("mr", "hi", "en") else "en"
    return localized_schemes(lang, profile, build_prefill(user, profile))


@router.get("/dashboard")
async def dashboard(request: Request):
    user = require_user(request)
    profile = Profile.model_validate_json(user["profile"])
    parts = [p for p in (profile.village, profile.district or profile.location) if p]
    if not parts and profile.state in STATE_CAPITALS:
        parts = [STATE_CAPITALS[profile.state]]
    tools = request.app.state.finale_tools
    reminders = await run_in_threadpool(request.app.state.accounts.list_reminders, user["id"])
    if not parts:
        return {"weather": {"data": None, "error": "no_location"}, "reminders": reminders}
    place = ", ".join(dict.fromkeys(parts))
    if profile.state:
        place = f"{place}, {profile.state}"
    feed = getattr(request.app.state, "live_feed", None)
    if feed:
        cached_weather = feed.get_cached_weather(place)
        if cached_weather:
            return {"weather": cached_weather, "reminders": reminders}
    if not tools:
        return {"weather": None, "reminders": reminders}
    weather_raw = await tools.run("get_weather", json.dumps({"location": place, "days": 3}), profile=profile.model_dump())
    weather_obj = json.loads(weather_raw)
    if feed:
        feed.save_weather_snapshot(place, weather_obj)
    return {
        "weather": weather_obj,
        "reminders": reminders,
    }
