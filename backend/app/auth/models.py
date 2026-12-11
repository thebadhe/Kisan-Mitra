import re
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator

from ..api.models import Language
from ..india_states import INDIAN_STATES, canonical_state

Label = Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)]


class Credentials(BaseModel):
    mobile: str = Field(max_length=20)
    password: str = Field(min_length=6, max_length=128)

    @field_validator("mobile")
    @classmethod
    def validate_mobile(cls, value):
        value = re.sub(r"[ -]", "", value).removeprefix("+91")
        if not re.fullmatch(r"[6-9][0-9]{9}", value):
            raise ValueError("Enter a ten-digit Indian mobile number")
        return value


class Registration(Credentials):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    village: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] = ""
    district: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] = ""
    state: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] = ""
    ui_language: Language = "en"
    voice_language: Literal["mr", "hi", "en", "kn", "ta", "te", "ml"] = "en"

    @field_validator("state")
    @classmethod
    def validate_state(cls, value):
        if value and canonical_state(value) not in INDIAN_STATES:
            raise ValueError("Choose an Indian state or union territory")
        return canonical_state(value)


class GuestRequest(BaseModel):
    ui_language: Language = "en"


class Profile(BaseModel):
    location: Label = ""
    village: Label = ""
    taluka: Label = ""
    district: Label = ""
    state: Label = ""
    lat: float | None = None
    lon: float | None = None
    land_acres: float | None = None
    irrigation_type: Label = ""
    crops: Annotated[str, StringConstraints(strip_whitespace=True, max_length=160)] = ""
    voice_language: Literal["mr", "hi", "en", "kn", "ta", "te", "ml"] = "en"
    voice_gender: Literal["female", "male"] = "female"
    ui_language: Language = "en"
    auto_read: bool = True
    slow_speech: bool = False
