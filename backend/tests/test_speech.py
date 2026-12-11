import asyncio
import base64
import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app.config import Settings
from backend.app.speech.indic_conformer import IndicTranscriber
from backend.app.ai.runtime import LocalAI
from backend.app.speech.whisper import WhisperTranscriber
from backend.app.offline.knowledge_service import LocalKnowledge
from backend.app.main import app
from backend.app.speech.tts import GoogleSpeech, SpeechRequest, SynthesisUnavailable


def test_local_asr_dispatch_and_capabilities(monkeypatch):
    monkeypatch.setenv("KISAN_MODE", "ai")
    monkeypatch.setenv("KISAN_TTS_PROVIDER", "auto")
    monkeypatch.setattr(IndicTranscriber, "transcribe", lambda self, data, lang: f"indic-{lang}")
    monkeypatch.setattr(WhisperTranscriber, "transcribe", lambda self, data, lang: f"whisper-{lang}")
    local_ai = LocalAI(Settings(Path(".")), LocalKnowledge())

    assert local_ai.transcribe(b"audio", "mr") == "indic-mr"
    assert local_ai.transcribe(b"audio", "hi") == "indic-hi"
    assert local_ai.transcribe(b"audio", "en") == "whisper-en"
    with TestClient(app) as client:
        capabilities = client.get("/api/capabilities").json()
        assert capabilities["providers"]["speech_synthesis"] == "gtts"
        assert capabilities["speech_recognition_by_language"] == local_ai.speech_providers


def test_gtts_validation_and_fallback_status(monkeypatch):
    async def unavailable(self, request):
        raise SynthesisUnavailable()

    monkeypatch.setenv("KISAN_MODE", "default")
    monkeypatch.setenv("KISAN_TTS_PROVIDER", "browser")
    monkeypatch.setattr(GoogleSpeech, "synthesize", unavailable)
    phrase = {"text": "नमस्कार", "language": "mr"}
    with TestClient(app) as client:
        assert client.post("/api/tts", json=phrase).status_code == 409
    monkeypatch.delenv("KISAN_TTS_PROVIDER", raising=False)
    with TestClient(app) as client:
        assert client.get("/api/health").is_success
        assert client.get("/api/capabilities").json()["providers"]["speech_synthesis"] == "gtts"
        response = client.post("/api/tts", json=phrase)
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "tts_unavailable"
        assert client.post("/api/tts", json={**phrase, "language": "fr"}).status_code == 422
        assert client.post("/api/tts", json={**phrase, "text": "x" * 1801}).status_code == 422


@pytest.mark.parametrize("valid", [True, False])
def test_gtts_pinned_tls_endpoint_and_rpc_decoding(valid):
    audio = b"\xff\xf3\x84\xc4"
    data = json.dumps([["wrb.fr", "jQ1olc", json.dumps([base64.b64encode(audio).decode()])]])

    def upstream(request):
        assert str(request.url) == "https://translate.google.com/_/TranslateWebserverUi/data/batchexecute"
        assert request.method == "POST"
        assert request.content.startswith(b"f.req=")
        return httpx.Response(200, content=f")]}}'\n\n{data}" if valid else "<html>unavailable</html>")

    async def run():
        speech = GoogleSpeech()
        await speech.close()
        speech.client = httpx.AsyncClient(transport=httpx.MockTransport(upstream))
        try:
            phrase = SpeechRequest(text="नमस्कार", language="mr")
            if valid:
                assert await speech.synthesize(phrase) == audio
            else:
                with pytest.raises(SynthesisUnavailable):
                    await speech.synthesize(phrase)
        finally:
            await speech.close()

    asyncio.run(run())
