from fastapi import HTTPException, Request

from ..conversation import ConversationEngine


def engine_for(request: Request) -> ConversationEngine:
    engine = request.app.state.engine
    if engine is None:
        raise HTTPException(status_code=503, detail="Local knowledge is unavailable")
    return engine
