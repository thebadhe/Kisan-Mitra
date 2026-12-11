import asyncio
import base64
import binascii
import hashlib
import io
import json
import logging
import os
import threading
import wave
from pathlib import Path
from typing import Annotated, Literal

import httpx
from gtts import gTTS
from pydantic import BaseModel, StringConstraints

from ..llm.schemas import Language as AnyLanguage
from .sentences import split_sentences

logger = logging.getLogger(__name__)

SPEAKERS = {
    "mr": "Sanjay", "hi": "Rohit", "kn": "Suresh",
    "ta": "Jaya", "te": "Prakash", "ml": "Anjali", "en": "Sanjay",
}
PARLER_SPEAKERS_BY_GENDER = {
    "mr": {"female": "Anjali", "male": "Sanjay"},
    "hi": {"female": "Anjali", "male": "Rohit"},
    "en": {"female": "Anjali", "male": "Sanjay"},
    "kn": {"female": "Anjali", "male": "Suresh"},
    "ta": {"female": "Jaya", "male": "Prakash"},
    "te": {"female": "Anjali", "male": "Prakash"},
    "ml": {"female": "Anjali", "male": "Suresh"},
}
SARVAM_LANGS = {
    "mr": "mr-IN", "hi": "hi-IN", "en": "en-IN",
    "kn": "kn-IN", "ta": "ta-IN", "te": "te-IN", "ml": "ml-IN",
}
# Live-verified bulbul:v4-flash regional persona speakers (female & male)
SARVAM_V4_VOICES = {
    "mr": {"female": "ishita_mr_conversational", "male": "nilesh_mr_conversation"},
    "hi": {"female": "kavya_hi_conversational", "male": "amit_hi_conversational"},
    "en": {"female": "aparna_en_companion", "male": "dev_en_conversational"},
    "kn": {"female": "chaitra_kn_conversation", "male": "chetan_kn_conversation"},
    "ta": {"female": "kavitha_te_conversation", "male": "gokul_ta_narration"},
    "te": {"female": "kavitha_te_conversation", "male": "tarun_te_narration"},
}
SARVAM_V3_VOICES = {"female": "priya", "male": "rahul"}

GOOGLE_TTS_URL = "https://translate.google.com/_/TranslateWebserverUi/data/batchexecute"
MAX_RESPONSE_BYTES = 1_000_000


class SpeechRequest(BaseModel):
    language: AnyLanguage | None = None
    lang: AnyLanguage | None = None
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2500)]
    speaker: str | None = None
    voice_gender: Literal["female", "male"] = "female"

    @property
    def target_lang(self) -> str:
        return self.lang or self.language or "mr"

    @property
    def resolved_gender(self) -> str:
        sp = (self.speaker or "").strip().lower()
        if sp in {"female", "male"}:
            return sp
        return self.voice_gender if self.voice_gender in {"female", "male"} else "female"


class SynthesisUnavailable(Exception):
    pass


def audio_from_rpc(response: bytes) -> bytes:
    # Google returns an XSSI prefix followed by one or more JSON records.
    for line in response.splitlines():
        if not line.startswith(b"[["):
            continue
        for record in json.loads(line):
            if isinstance(record, list) and len(record) > 2 and record[:2] == ["wrb.fr", gTTS.GOOGLE_TTS_RPC]:
                payload = json.loads(record[2])
                if isinstance(payload, list) and payload and isinstance(payload[0], str):
                    audio = base64.b64decode(payload[0], validate=True)
                    if audio.startswith(b"ID3") or (len(audio) >= 2 and audio[0] == 0xFF and audio[1] & 0xE0 == 0xE0):
                        return audio
    raise SynthesisUnavailable()


class GoogleSpeech:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=6.0, follow_redirects=False)
        self.slots = asyncio.Semaphore(2)

    async def close(self):
        await self.client.aclose()

    async def _audio_chunk(self, body: str) -> bytes:
        # Use gTTS to prepare the RPC and HTTPX to keep TLS verification enabled.
        async with self.client.stream("POST", GOOGLE_TTS_URL, headers=gTTS.GOOGLE_TTS_HEADERS,
                                      content=body) as response:
            response.raise_for_status()
            data = bytearray()
            async for chunk in response.aiter_bytes():
                if len(data) + len(chunk) > MAX_RESPONSE_BYTES:
                    raise SynthesisUnavailable()
                data.extend(chunk)
        return audio_from_rpc(data)

    async def synthesize(self, request: SpeechRequest) -> bytes:
        try:
            lang = request.target_lang
            gtts_lang = lang if lang in {"mr", "hi", "en", "kn", "ta", "te", "ml"} else "en"
            bodies = gTTS(request.text, lang=gtts_lang, lang_check=False).get_bodies()
            async with asyncio.timeout(18), self.slots:
                parts = [await self._audio_chunk(body) for body in bodies]
            return b"".join(parts)
        except (httpx.HTTPError, TimeoutError, AssertionError, ValueError, TypeError, binascii.Error) as exc:
            raise SynthesisUnavailable() from exc


class TTSService:
    def __init__(
        self,
        *,
        sarvam_key: str = "",
        hf_token: str = "",
        model_cache: Path = Path(".models"),
        first_sentence_timeout: float = 8.0,
        device: str = "cpu",
    ):
        self.sarvam_key = sarvam_key.strip()
        self.hf_token = hf_token.strip() or None
        self.model_cache = model_cache.resolve()
        self.cache_dir = self.model_cache / "tts_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.timeout = first_sentence_timeout
        self.device = device
        self.gtts = GoogleSpeech()
        self.http = httpx.AsyncClient(timeout=15) if self.sarvam_key else None
        self._parler_lock = threading.Lock()
        self._parler_task: asyncio.Task | None = None
        self.load_error: str | None = None
        self._parler = None
        self._tok = None
        self._desc_tok = None

    async def close(self):
        await self.gtts.close()
        if self.http:
            await self.http.aclose()

    def _load_parler(self):
        if self._parler is None:
            with self._parler_lock:
                if self._parler is None:
                    os.environ["HF_HOME"] = str(self.model_cache)
                    import torch
                    from parler_tts import ParlerTTSForConditionalGeneration
                    from transformers import AutoTokenizer

                    target = self.device if (self.device != "cpu" and torch.cuda.is_available()) else "cpu"
                    self._parler = ParlerTTSForConditionalGeneration.from_pretrained(
                        "ai4bharat/indic-parler-tts", token=self.hf_token,
                    ).to(target)
                    self._tok = AutoTokenizer.from_pretrained("ai4bharat/indic-parler-tts", token=self.hf_token)
                    self._desc_tok = AutoTokenizer.from_pretrained(self._parler.config.text_encoder._name_or_path, token=self.hf_token)
                    self.load_error = None
        return self._parler, self._tok, self._desc_tok

    async def warmup(self):
        try:
            await asyncio.to_thread(self._load_parler)
        except Exception as exc:
            self.load_error = f"{type(exc).__name__}: {str(exc)[:160]}"
            logger.exception("Parler-TTS startup warm-up failed")

    def _parler_wav(self, sentences: list[str], speaker: str) -> bytes:
        import numpy as np
        import torch

        model, tok, desc_tok = self._load_parler()
        dev = next(model.parameters()).device
        desc = f"{speaker} speaks in a calm, warm, gentle tone at a normal, steady pace with no background noise."
        d_ids = desc_tok(desc, return_tensors="pt").to(dev)
        chunks = []
        for s in sentences:
            p_ids = tok(s, return_tensors="pt").to(dev)
            with torch.no_grad():
                audio = model.generate(
                    input_ids=d_ids.input_ids, attention_mask=d_ids.attention_mask,
                    prompt_input_ids=p_ids.input_ids, prompt_attention_mask=p_ids.attention_mask,
                )
            chunks.append(audio.cpu().numpy().squeeze())
        pcm = (np.clip(np.concatenate(chunks), -1.0, 1.0) * 32767.0).astype(np.int16)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(model.config.sampling_rate)
            wf.writeframes(pcm.tobytes())
        return buf.getvalue()

    async def _sarvam_v4_mp3(self, text: str, lang: str, speaker: str) -> bytes:
        if not self.http:
            raise SynthesisUnavailable()
        resp = await self.http.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={"api-subscription-key": self.sarvam_key},
            json={
                "text": text[:2500],
                "target_language_code": SARVAM_LANGS.get(lang, "mr-IN"),
                "model": "bulbul:v4-flash",
                "speaker": speaker,
                "pace": 1.0,
                "output_audio_codec": "mp3",
            },
        )
        resp.raise_for_status()
        audios = resp.json().get("audios") or []
        if not audios:
            raise SynthesisUnavailable()
        return base64.b64decode(audios[0])

    async def _sarvam_v3_wav(self, text: str, lang: str, speaker: str = "priya") -> bytes:
        if not self.http:
            raise SynthesisUnavailable()
        resp = await self.http.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={"api-subscription-key": self.sarvam_key},
            json={
                "inputs": [text[:1500]],
                "target_language_code": SARVAM_LANGS.get(lang, "mr-IN"),
                "model": "bulbul:v3",
                "speaker": speaker,
                "pace": 1.0,
            },
        )
        resp.raise_for_status()
        audios = resp.json().get("audios") or []
        if not audios:
            raise SynthesisUnavailable()
        return base64.b64decode(audios[0])

    def _cache_key(self, text: str, lang: str, speaker: str) -> str:
        return hashlib.sha256(f"{text}|{lang}|{speaker}".encode()).hexdigest()[:24]

    async def synthesize(self, request: SpeechRequest, *, allow_parler: bool = True) -> tuple[bytes, str, str]:
        lang = request.target_lang
        gender = request.resolved_gender
        explicit_speaker = (
            request.speaker.strip()
            if request.speaker and request.speaker.strip().lower() not in {"female", "male"}
            else None
        )
        parler_speaker = explicit_speaker or PARLER_SPEAKERS_BY_GENDER.get(lang, {}).get(gender, SPEAKERS.get(lang, "Sanjay"))
        v4_speaker = explicit_speaker if (explicit_speaker and "_" in explicit_speaker) else SARVAM_V4_VOICES.get(lang, {}).get(gender)
        v3_speaker = explicit_speaker if (explicit_speaker and "_" not in explicit_speaker) else SARVAM_V3_VOICES.get(gender, "priya")

        voice_tag = f"v4:{v4_speaker}|v3:{v3_speaker}|p:{parler_speaker}"
        key = self._cache_key(request.text, lang, voice_tag)
        for ext, ctype in (("mp3", "audio/mpeg"), ("wav", "audio/wav")):
            path = self.cache_dir / f"{key}.{ext}"
            if path.exists():
                return path.read_bytes(), ctype, "cache"

        if allow_parler and self.device != "cpu" and (self._parler_task is None or self._parler_task.done()):
            sentences = split_sentences(request.text)
            task = asyncio.create_task(asyncio.to_thread(self._parler_wav, sentences, parler_speaker))
            self._parler_task = task
            task.add_done_callback(lambda t: None if t.cancelled() else t.exception())
            try:
                wav = await asyncio.wait_for(asyncio.shield(task), timeout=self.timeout)
                (self.cache_dir / f"{key}.wav").write_bytes(wav)
                return wav, "audio/wav", "parler"
            except Exception as exc:
                if not isinstance(exc, TimeoutError):
                    self.load_error = f"{type(exc).__name__}: {str(exc)[:160]}"
                logger.info("Parler-TTS fallback (%s)", type(exc).__name__)

        if self.http:
            if v4_speaker:
                try:
                    mp3 = await self._sarvam_v4_mp3(request.text, lang, v4_speaker)
                    (self.cache_dir / f"{key}.mp3").write_bytes(mp3)
                    return mp3, "audio/mpeg", "sarvam-v4-flash"
                except Exception as exc:
                    logger.warning("Sarvam bulbul:v4-flash failed for %s/%s (%s); trying v3", lang, v4_speaker, type(exc).__name__)
            try:
                wav = await self._sarvam_v3_wav(request.text, lang, v3_speaker)
                (self.cache_dir / f"{key}.wav").write_bytes(wav)
                return wav, "audio/wav", "sarvam-v3"
            except Exception as exc:
                logger.warning("Sarvam bulbul:v3 failed (%s)", type(exc).__name__)

        mp3 = await self.gtts.synthesize(request)
        (self.cache_dir / f"{key}.mp3").write_bytes(mp3)
        return mp3, "audio/mpeg", "gtts"
