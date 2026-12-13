import asyncio
import io
import logging
import os
from pathlib import Path
import re
import threading
from time import perf_counter
import wave

_BOOT_MODELS = Path(os.getenv("KISAN_MODEL_CACHE", ".models")).resolve()
os.environ.setdefault("HF_HOME", str(_BOOT_MODELS))
os.environ.setdefault("HF_HUB_CACHE", str(_BOOT_MODELS / "hub"))
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(_BOOT_MODELS / "hub"))
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import httpx

from ..config import Settings
from .audio import SAMPLE_RATE, decode_audio
from .whisper import WhisperTranscriber

logger = logging.getLogger(__name__)

CONFORMER_LANGS = ("mr", "hi", "kn", "ta", "te", "ml")
SARVAM_LANGS = {
    "mr": "mr-IN", "hi": "hi-IN", "en": "en-IN",
    "kn": "kn-IN", "ta": "ta-IN", "te": "te-IN", "ml": "ml-IN",
}


def _pcm_to_wav(samples) -> bytes:
    import numpy as np

    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())
    return buf.getvalue()


class SpeechToText:
    def __init__(self, settings: Settings, *, sarvam_key: str = "", hf_token: str = "", model_cache: Path = Path(".models")):
        self.settings = settings
        self.sarvam_key = sarvam_key.strip()
        self.hf_token = hf_token.strip() or None
        self.model_cache = model_cache.resolve()
        self.whisper = WhisperTranscriber(settings)
        self._conformer = None
        self._conformer_lock = threading.Lock()
        self.load_error: str | None = None
        self.http = httpx.AsyncClient(timeout=15) if self.sarvam_key else None

    async def close(self):
        if self.http:
            await self.http.aclose()

    def _load_conformer(self):
        if self._conformer is None:
            with self._conformer_lock:
                if self._conformer is None:
                    hub_dir = self.model_cache / "hub"
                    os.environ["HF_HOME"] = str(self.model_cache)
                    os.environ["HF_HUB_CACHE"] = str(hub_dir)
                    os.environ["HUGGINGFACE_HUB_CACHE"] = str(hub_dir)
                    import huggingface_hub.constants as hf_const
                    from transformers import AutoModel

                    hf_const.HF_HOME = str(self.model_cache)
                    hf_const.HF_HUB_CACHE = str(hub_dir)
                    hf_const.HUGGINGFACE_HUB_CACHE = str(hub_dir)

                    cached_repo = hub_dir / "models--ai4bharat--indic-conformer-600m-multilingual"
                    has_local_snapshots = (cached_repo / "snapshots").is_dir() and any(
                        (cached_repo / "snapshots").iterdir()
                    )
                    prev_offline = hf_const.HF_HUB_OFFLINE
                    try:
                        if has_local_snapshots:
                            hf_const.HF_HUB_OFFLINE = True
                        self._conformer = AutoModel.from_pretrained(
                            "ai4bharat/indic-conformer-600m-multilingual",
                            trust_remote_code=True,
                            token=self.hf_token,
                            cache_dir=str(hub_dir),
                            local_files_only=has_local_snapshots,
                        )
                    except Exception:
                        if not has_local_snapshots:
                            raise
                        hf_const.HF_HUB_OFFLINE = False
                        self._conformer = AutoModel.from_pretrained(
                            "ai4bharat/indic-conformer-600m-multilingual",
                            trust_remote_code=True,
                            token=self.hf_token,
                            cache_dir=str(hub_dir),
                        )
                    finally:
                        hf_const.HF_HUB_OFFLINE = prev_offline
                    self.load_error = None
        return self._conformer

    async def warmup(self):
        try:
            await asyncio.to_thread(self._load_conformer)
        except Exception as exc:
            self.load_error = f"{type(exc).__name__}: {str(exc)[:160]}"
            logger.exception("Conformer 600M startup warm-up failed")

    def _transcribe_conformer600(self, data: bytes, lang: str) -> str:
        import torch

        audio = decode_audio(data)
        model = self._load_conformer()
        wav = torch.from_numpy(audio).unsqueeze(0)
        raw = (model(wav, lang, "ctc") or "").strip()[:600]
        if raw in {"अ", "ह", "ं"}:
            return ""
        raw = re.sub(r"^अ\s+(?=\S+\s+\S+)", "", raw).strip()
        return raw

    def _transcribe_local_whisper(self, data: bytes, lang: str) -> str:
        return self.whisper.transcribe(data, lang).transcript

    async def _transcribe_sarvam(self, data: bytes, lang: str) -> str:
        if not self.http:
            raise RuntimeError("Sarvam key not configured")
        wav_bytes = _pcm_to_wav(decode_audio(data))
        resp = await self.http.post(
            "https://api.sarvam.ai/speech-to-text",
            headers={"api-subscription-key": self.sarvam_key},
            files={"file": ("audio.wav", wav_bytes, "audio/wav")},
            data={"language_code": SARVAM_LANGS.get(lang, "unknown"), "model": "saaras:v3"},
        )
        resp.raise_for_status()
        return (resp.json().get("transcript") or "").strip()[:600]

    async def transcribe(self, data: bytes, lang: str) -> dict:
        t0 = perf_counter()
        if lang in CONFORMER_LANGS:
            chain = ("conformer-600m", "sarvam", "whisper")
        else:
            whisper_cached = (
                self.model_cache / "hub" / f"models--Systran--faster-whisper-{self.settings.whisper}"
            ).is_dir()
            chain = ("whisper", "sarvam") if (whisper_cached or not self.http) else ("sarvam", "whisper")

        last_err = None
        for engine in chain:
            try:
                if engine == "conformer-600m":
                    text = await asyncio.to_thread(self._transcribe_conformer600, data, lang)
                elif engine == "whisper":
                    text = await asyncio.to_thread(self._transcribe_local_whisper, data, lang)
                else:
                    text = await self._transcribe_sarvam(data, lang)
                return {"text": text, "lang": lang, "engine": engine, "ms": round((perf_counter() - t0) * 1000, 1)}
            except Exception as exc:
                logger.warning("STT engine %s failed for %s (%s: %s)", engine, lang, type(exc).__name__, str(exc)[:120])
                last_err = exc
        raise RuntimeError(f"All STT engines failed: {last_err}") from last_err
