import base64
import json
import logging

import httpx
from pydantic import ValidationError

from .advisor import extract_json
from .prompts import LANGUAGE_NAMES
from .providers import LLMClient
from .schemas import VisionObservation

logger = logging.getLogger(__name__)

GROQ_DEFAULT_VISION_MODEL = "qwen/qwen3.8-27b"
DEPRECATED_GROQ_VISION_MODELS = {
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "qwen/qwen3.6-27b",
    "llama-3.2-11b-vision-preview",
    "llama-3.2-90b-vision-preview",
}

VISION_PROMPT_TEMPLATE = """Inspect this crop/plant photo as an agricultural plant pathologist and return ONLY one JSON object (no markdown fences, no extra text) with keys:
- crop (string|null): detected crop or plant name in {lang_name}
- affected_part (string|null): plant part affected (e.g. leaves, stem, fruit, root) in {lang_name}
- visible_symptoms (list of short strings, max 6): concise visible signs in {lang_name}
- possible_causes (list of short strings, max 3): likely diseases, pests, or deficiencies in {lang_name}
- severity ("low"|"medium"|"high"|"unknown"): exact lowercase English enum
- confidence ("low"|"medium"|"high"): exact lowercase English enum
- photo_quality_issues (list of short strings, max 3): issues like blurry, dark, or too far in {lang_name} (empty list [] if clear)
If the image does NOT show a real plant or crop (for example a logo, icon, illustration, cartoon, screenshot, person, or object), you MUST set crop: null, affected_part: null, visible_symptoms: [], possible_causes: [], severity: "unknown", confidence: "low", and state the reason inside photo_quality_issues.
Never include chemical pesticide dosages or claim a 100% guaranteed lab diagnosis."""


def detect_image_type(data: bytes) -> tuple[str, str] | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg", "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", "image/png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp", "image/webp"
    return None


def _coerce_observation(raw_text: str) -> VisionObservation:
    snippet = extract_json(raw_text)
    try:
        data = json.loads(snippet)
    except ValueError:
        return VisionObservation.model_validate_json(snippet)

    if not isinstance(data, dict):
        return VisionObservation.model_validate_json(snippet)

    sev = str(data.get("severity") or "unknown").strip().lower()
    if sev not in {"low", "medium", "high", "unknown"}:
        sev = "medium" if "mod" in sev else "unknown"

    conf = str(data.get("confidence") or "medium").strip().lower()
    if conf not in {"low", "medium", "high"}:
        conf = "medium"

    def _clean_list(val, cap: int) -> list[str]:
        if not isinstance(val, list):
            return []
        return [str(x).strip()[:120] for x in val if str(x).strip()][:cap]

    normalized = {
        "crop": (str(data["crop"]).strip()[:80] if data.get("crop") else None),
        "affected_part": (str(data["affected_part"]).strip()[:80] if data.get("affected_part") else None),
        "visible_symptoms": _clean_list(data.get("visible_symptoms"), 8),
        "possible_causes": _clean_list(data.get("possible_causes"), 3),
        "severity": sev,
        "confidence": conf,
        "photo_quality_issues": _clean_list(data.get("photo_quality_issues"), 4),
    }
    return VisionObservation.model_validate(normalized)


async def analyze_photo(
    client: LLMClient,
    vision_model: str,
    data: bytes,
    mime: str,
    *,
    voice_lang: str = "en",
) -> VisionObservation | None:
    lang_name = LANGUAGE_NAMES.get(voice_lang, "English")
    prompt = VISION_PROMPT_TEMPLATE.format(lang_name=lang_name)
    b64 = base64.b64encode(data).decode("ascii")
    messages = [{
        "role": "user",
        "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
        ],
    }]

    providers = []
    if client._groq:
        configured = (vision_model or "").strip()
        effective_groq_vision = (
            GROQ_DEFAULT_VISION_MODEL
            if (not configured or configured in DEPRECATED_GROQ_VISION_MODELS)
            else configured
        )
        providers.append(("groq-vision", client._groq, effective_groq_vision))
    if client._gemini:
        providers.append(("gemini-vision", client._gemini, client.fallback_model))

    for name, http, model in providers:
        try:
            req_body = {"model": model, "messages": messages, "temperature": 0.2, "max_tokens": 1000}
            if name == "groq-vision":
                req_body["reasoning_effort"] = "low"
            resp = await http.post("chat/completions", json=req_body)
            if resp.status_code == 400 and "reasoning_effort" in resp.text:
                req_body.pop("reasoning_effort", None)
                resp = await http.post("chat/completions", json=req_body)
            resp.raise_for_status()
            raw = resp.json()["choices"][0]["message"]["content"] or ""
            try:
                return _coerce_observation(raw)
            except ValidationError as err:
                retry = await http.post(
                    "chat/completions",
                    json={
                        "model": model,
                        "messages": [
                            *messages,
                            {"role": "assistant", "content": raw},
                            {"role": "user", "content": f"Fix JSON ({str(err.errors())[:350]}). Return only valid JSON."},
                        ],
                        "temperature": 0.1,
                        "max_tokens": 600,
                    },
                )
                retry.raise_for_status()
                fixed = retry.json()["choices"][0]["message"]["content"] or ""
                return _coerce_observation(fixed)
        except httpx.HTTPStatusError as exc:
            logger.warning("Vision %s (%s) failed (%s): %s", name, model, exc.response.status_code, exc.response.text[:160])
        except (httpx.HTTPError, ValidationError, KeyError, IndexError, ValueError) as exc:
            logger.warning("Vision %s (%s) failed (%s)", name, model, type(exc).__name__)
    return None
