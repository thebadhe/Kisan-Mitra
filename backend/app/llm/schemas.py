from typing import Literal
from pydantic import BaseModel, Field, ValidationInfo, model_validator

Language = Literal["mr", "hi", "en", "kn", "ta", "te", "ml"]
AnswerKind = Literal["chat", "answer", "advice", "clarify"]
AnswerMode = Literal["normal", "detail"]


class SpeechSegment(BaseModel):
    key: str
    text: str


class Source(BaseModel):
    ref: str | None = None
    title: str = Field(max_length=200)
    url: str | None = None
    domain: str | None = None
    date: str | None = None
    official: bool = False


class Answer(BaseModel):
    kind: AnswerKind
    headline: str = Field(min_length=1, max_length=300)
    explanation: str | None = Field(default=None, max_length=700)
    steps: list[str] = Field(default_factory=list, max_length=8)
    question: str | None = Field(default=None, max_length=140)
    context_note: str | None = Field(default=None, max_length=160)
    source_refs: list[str] = Field(default_factory=list, max_length=3)
    follow_ups: list[str] = Field(default_factory=list, max_length=3)
    needs_expert: bool = False
    language: Language

    @model_validator(mode="after")
    def _validate_by_kind_and_mode(self, info: ValidationInfo):
        mode = (info.context or {}).get("mode", "normal")
        max_headline = 300 if mode == "detail" else 220
        max_explanation = 700 if mode == "detail" else 480
        max_steps = 8 if mode == "detail" else 4

        if len(self.headline) > max_headline:
            raise ValueError(f"headline must be <= {max_headline} chars in {mode} mode")
        if self.explanation and len(self.explanation) > max_explanation:
            raise ValueError(f"explanation must be <= {max_explanation} chars in {mode} mode")
        if len(self.steps) > max_steps:
            raise ValueError(f"steps must be <= {max_steps} items in {mode} mode")
        for i, step in enumerate(self.steps):
            if len(step) > 220:
                raise ValueError(f"steps[{i}] must be <= 220 chars")
        for i, fq in enumerate(self.follow_ups):
            if len(fq) > 80:
                raise ValueError(f"follow_ups[{i}] must be <= 80 chars")

        if mode == "detail" and self.kind == "chat":
            raise ValueError("kind 'chat' is not allowed in detail mode")

        if self.kind == "chat":
            if (
                self.steps
                or self.source_refs
                or self.follow_ups
                or self.question is not None
                or self.context_note is not None
                or self.needs_expert
            ):
                raise ValueError("kind 'chat' must not include steps, source_refs, follow_ups, question, context_note, or needs_expert")
        elif self.kind == "clarify":
            if not (self.question and self.question.strip()):
                raise ValueError("kind 'clarify' requires a non-empty question")
            if len(self.steps) > 2:
                raise ValueError("kind 'clarify' allows at most 2 steps")
        elif self.kind == "advice":
            if len(self.steps) < 1:
                raise ValueError("kind 'advice' requires at least 1 step")

        return self


class VisionObservation(BaseModel):
    crop: str | None = None
    visible_symptoms: list[str] = Field(default_factory=list, max_length=8)
    affected_part: str | None = None
    severity: Literal["low", "medium", "high", "unknown"] = "unknown"
    possible_causes: list[str] = Field(default_factory=list, max_length=3)
    confidence: Literal["low", "medium", "high"] = "low"
    photo_quality_issues: list[str] = Field(default_factory=list)


class AnswerOut(BaseModel):
    kind: AnswerKind
    headline: str
    explanation: str | None = None
    steps: list[str] = Field(default_factory=list)
    question: str | None = None
    context_note: str | None = None
    follow_ups: list[str] = Field(default_factory=list)
    needs_expert: bool = False
    language: Language
    mode: AnswerMode = "normal"
    speech: list[SpeechSegment] = Field(default_factory=list)
    spoken_text: str = ""
    sources: list[Source] = Field(default_factory=list)
    tool_errors: list[str] = Field(default_factory=list)
    tools_used: list[str] = Field(default_factory=list)
    observation: VisionObservation | None = None
    image_url: str | None = None
    mandi_insight: dict | None = None
    scheme_card: dict | None = None
    conversation_id: int
    message_id: int


class Function(BaseModel):
    name: str
    arguments: str = Field(max_length=4000)


class Call(BaseModel):
    id: str = Field(min_length=1, max_length=150)
    type: Literal["function"]
    function: Function


class AssistantMessage(BaseModel):
    role: Literal["assistant"]
    content: str | None = Field(default=None, max_length=12000)
    tool_calls: list[Call] | None = Field(default=None, max_length=6)
