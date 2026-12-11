from fastapi import APIRouter, Request, Response

from ..auth.accounts import COOKIE, COOKIES, current_user, require_user, set_login
from ..auth.models import Credentials, GuestRequest, Profile, Registration
from ..india_states import canonical_state

router = APIRouter(prefix="/api")


@router.post("/auth/register", status_code=201)
def register(form: Registration, request: Request, response: Response):
    return set_login(request, response, request.app.state.accounts.register(form))


@router.post("/auth/login")
def login(form: Credentials, request: Request, response: Response):
    return set_login(request, response, request.app.state.accounts.login(form))


@router.post("/auth/guest", status_code=201)
def guest(request: Request, response: Response, body: GuestRequest | None = None):
    lang = body.ui_language if body else "en"
    return set_login(request, response, request.app.state.accounts.guest(lang))


@router.post("/auth/logout")
def logout(request: Request, response: Response):
    request.app.state.accounts.logout(request.cookies.get(COOKIE))
    response.delete_cookie(COOKIE, **COOKIES)
    return {"ok": True}


@router.get("/me")
def me(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    user = current_user(request)
    if not user:
        return {"name": None, "is_guest": False, "profile": None}
    return {"name": user["name"], "is_guest": bool(user["is_guest"]), "profile": Profile.model_validate_json(user["profile"])}


@router.get("/profile")
def get_profile(request: Request):
    user = require_user(request)
    return Profile.model_validate_json(user["profile"])


@router.put("/profile")
def update_profile(profile: Profile, request: Request):
    user = require_user(request)
    old = Profile.model_validate_json(user["profile"])
    place_keys = ("village", "taluka", "district", "state")
    if any(getattr(old, k).strip().lower() != getattr(profile, k).strip().lower() for k in place_keys):
        # Location changed: drop stale coordinates so weather is looked up for the new place.
        profile = profile.model_copy(update={
            "lat": None, "lon": None,
            "location": profile.village or profile.district or profile.location,
        })
    profile = profile.model_copy(update={"state": canonical_state(profile.state)})
    request.app.state.accounts.profile(user["id"], profile)
    return profile


@router.get("/history")
def history(request: Request, response: Response):
    user = require_user(request)
    response.headers["Cache-Control"] = "no-store"
    return [{"id": f"saved-{turn}", "question": question, **reply.model_dump(mode="json")}
            for turn, question, reply in request.app.state.accounts.history(user["id"])]
