from fastapi import HTTPException, Request

from .models import Profile
from .security import SESSION_TTL, token_hash

COOKIE = "kisan_session"
COOKIES = dict(httponly=True, samesite="strict", path="/api")


def session_key(user, guest_id):
    return f"account_{user['id']}_{user['history_generation']}" if user else f"guest_{token_hash(guest_id).hex()}"


def current_user(request: Request):
    return request.app.state.accounts.user(request.cookies.get(COOKIE))


def require_user(request: Request):
    user = current_user(request)
    if not user:
        raise HTTPException(401, detail={"code": "sign_in_required"})
    return user


def set_login(request, response, login):
    token, _ = login
    store = request.app.state.accounts
    store.logout(request.cookies.get(COOKIE))
    response.set_cookie(COOKIE, token, max_age=SESSION_TTL,
                        secure=request.url.scheme == "https" or request.app.state.settings.secure_cookie, **COOKIES)
    response.headers["Cache-Control"] = "no-store"
    user = store.user(token)
    return {"name": user["name"], "is_guest": bool(user["is_guest"]), "profile": Profile.model_validate_json(user["profile"])}
