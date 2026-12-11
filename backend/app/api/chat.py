import asyncio
from threading import Event

from fastapi import APIRouter, Request
from starlette.concurrency import run_in_threadpool

from ..auth.accounts import current_user, session_key
from ..auth.models import Profile
from ..config import AIError
from .dependencies import engine_for
from .models import ChatRequest, ChatResponse, SessionRequest

router = APIRouter(prefix="/api")


@router.post("/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, request: Request):
    store = request.app.state.accounts
    user = await run_in_threadpool(current_user, request)
    scoped = body.model_copy(update={"session_id": session_key(user, body.session_id)})
    reply = await answer(scoped, request, user)
    if user:
        return await run_in_threadpool(store.save, user, body, reply)
    return reply.model_copy(update={"session_id": body.session_id})


async def answer(body: ChatRequest, request: Request, user):
    engine = engine_for(request)
    ai = request.app.state.local_ai
    live = request.app.state.live_chat
    advisor = request.app.state.advisor
    if live:
        location = Profile.model_validate_json(user["profile"]).location if user else ""
        external = await live.route(body, default_location=location)
        if external:
            return external
    if advisor:
        baseline = engine.chat(body)
        previous = await run_in_threadpool(request.app.state.accounts.history, user["id"], 3) if user else []
        online = await advisor.answer(body, baseline, [(question, reply) for _, question, reply in previous])
        if online:
            return online
        if not ai:
            return await live.after_local(body, baseline)
    if not ai:
        reply = engine.chat(body)
        return await live.after_local(body, reply) if live else reply

    async with ai.reserve():
        cancelled = Event()
        try:
            if advisor:
                reply = await ai.run(ai.answers.answer, body, baseline)
            else:
                reply = await ai.run(engine.chat, body, ai.answers.answer, cancelled.is_set)
        except (AIError, asyncio.CancelledError):
            cancelled.set()
            raise
    return await live.after_local(body, reply, ai) if live else reply


@router.post("/session/reset")
async def reset(body: SessionRequest, request: Request):
    user = await run_in_threadpool(current_user, request)
    if user:
        await run_in_threadpool(request.app.state.accounts.clear, user["id"])
    scope = session_key(user, body.session_id)
    engine_for(request).reset(scope)
    if request.app.state.live_chat:
        request.app.state.live_chat.reset(scope)
    return {"session_id": body.session_id, "cleared": True}
