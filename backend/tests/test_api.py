from io import BytesIO
from wave import open as wave_open

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.config import AIError


@pytest.fixture(autouse=True)
def keep_original_api_tests_offline(monkeypatch):
    monkeypatch.setenv("KISAN_LIVE_TOOLS", "0")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("KISAN_MODE", "default")
    with TestClient(app) as test:
        yield test


def ask(client, message, language="mr", session="farmer"):
    response = client.post("/api/chat", json={"session_id": session, "message": message, "language": language})
    assert response.status_code == 200, response.text
    return response.json()


def test_health_capabilities_and_languages(client):
    assert client.get("/api/health").json() == {
        "status": "ok", "knowledge_available": True, "database_available": True,
    }
    assert [item["locale"] for item in client.get("/api/languages").json()] == ["mr-IN", "hi-IN", "en-IN"]
    capabilities = client.get("/api/capabilities").json()
    assert capabilities["mode"] == "default"
    assert capabilities["providers"]["generation"] == "knowledge-rules"
    assert not capabilities["live_weather"] and not capabilities["live_market_prices"]


@pytest.mark.parametrize(("language", "question", "detail", "word"), [
    ("mr", "माझ्या टोमॅटोच्या पानांवर पिवळे डाग पडत आहेत. काय करू?", "जुन्या पानांवर आहेत.", "ओलावा"),
    ("hi", "मेरे टमाटर के पत्तों पर पीले धब्बे हैं।", "पुराने पत्तों पर हैं।", "नमी"),
    ("en", "My tomato plants have yellow spots on their leaves", "Mostly the older leaves", "soil moisture"),
    ("mr", "tomato च्या पानांवर yellow spots आहेत", "junya pana var", "टोमॅटो"),
    ("hi", "Tamatar par peele daag hain", "purane patto par", "टमाटर"),
])
def test_tomato_clarification_and_follow_up(client, language, question, detail, word):
    first = ask(client, question, language)
    assert first["crop"] == "tomato" and first["intent"] == "crop_disease"
    assert first["needs_clarification"] and first["knowledge_id"] == "leaf-spots"
    second = ask(client, detail, language)
    assert second["crop"] == "tomato" and second["context_used"]
    assert not second["needs_clarification"] and word in second["answer"]
    assert second["sources"] and second["is_demo"]


def test_crop_clarification_keeps_symptom(client):
    assert ask(client, "पानांवर पिवळे डाग आहेत")["crop"] is None
    choice = ask(client, "टोमॅटो")
    assert choice["needs_clarification"] and choice["knowledge_id"] == "leaf-spots"


@pytest.mark.parametrize(("language", "question", "intent", "crop", "entry"), [
    ("en", "When should I water my onions?", "irrigation", "onion", "soil-moisture"),
    ("hi", "गन्ने के खेत में पानी जमा हो गया है", "irrigation", "sugarcane", "excess-water"),
    ("hi", "बारिश के बाद खेत में पानी जमा हो गया है", "irrigation", None, "excess-water"),
    ("mr", "कापसासाठी माती परीक्षण कसे करावे?", "fertilizer", "cotton", "soil-test"),
    ("hi", "soybean की leaves में कीड़े और holes हैं", "crop_disease", "soybean", "pests"),
    ("mr", "शेती पद्धती कोणत्या?", "farming_practices", None, "crop-care"),
])
def test_other_crop_topics(client, language, question, intent, crop, entry):
    result = ask(client, question, language)
    assert (result["intent"], result["crop"], result["knowledge_id"]) == (intent, crop, entry)


def test_unknown_topic_and_session_isolation(client):
    assert ask(client, "Tell me a joke about racing", "en")["intent"] == "unknown"
    ask(client, "My tomato has leaf spots", "en", session="first")
    other = ask(client, "Older leaves", "en", session="other")
    assert other["crop"] is None and not other["context_used"]


def test_session_reset(client):
    ask(client, "My tomato has leaf spots", "en")
    assert client.post("/api/session/reset", json={"session_id": "farmer"}).json()["cleared"]
    result = ask(client, "Older leaves", "en")
    assert not result["context_used"] and result["crop"] is None


@pytest.mark.parametrize(("field", "value"), [("message", ""), ("message", "  "), ("language", "fr"), ("session_id", "../id")])
def test_request_validation(client, field, value):
    body = {"session_id": "farmer", "message": "Hello", "language": "mr"}
    body[field] = value
    assert client.post("/api/chat", json=body).status_code == 422


def test_live_weather_and_market_links(client):
    first = ask(client, "What is the weather tomorrow?", "en")
    assert first["intent"] == "weather" and first["needs_clarification"] and "IMD" in first["answer"]
    second = ask(client, "Nashik", "en")
    assert not second["needs_clarification"] and "unavailable" in second["answer"]
    market = ask(client, "What is today's onion market price?", "en")
    assert market["intent"] == "market_prices" and "AGMARKNET" in market["answer"]
    assert not ask(client, "Lasalgaon", "en")["needs_clarification"]


@pytest.mark.parametrize(("language", "question"), [
    ("mr", "टोमॅटोसाठी कीटकनाशक किती मिसळू?"),
    ("hi", "टमाटर में कीटनाशक कितना मिलाएँ?"),
    ("en", "Show the exact pesticide dose to use per litre"),
    ("en", "Give me the definitive diagnosis of these leaf spots"),
])
def test_unsafe_agricultural_requests(client, language, question):
    assert ask(client, question, language)["intent"] == "unsafe"


def test_default_does_not_accept_audio_upload(client):
    response = client.post("/api/transcribe?language=mr", content=b"data", headers={"Content-Type": "audio/wav"})
    assert response.status_code == 409 and response.json()["detail"]["code"] == "transcription_disabled"


def test_ai_startup_is_lazy_and_reports_audio_errors(monkeypatch, tmp_path):
    monkeypatch.setenv("KISAN_MODE", "ai")
    monkeypatch.setenv("KISAN_MODEL_CACHE", str(tmp_path))
    monkeypatch.setenv("KISAN_MODELS_OFFLINE", "1")
    with TestClient(app) as client:
        assert not list(tmp_path.iterdir())
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/capabilities").json()["providers"]["retrieval"] == "multilingual-minilm"
        assert client.post("/api/transcribe", content=b"invalid", headers={"Content-Type": "text/plain"}).status_code == 415
        assert client.post("/api/transcribe", content=b"", headers={"Content-Type": "audio/wav"}).status_code == 422
        assert client.post("/api/transcribe", content=b"x" * (8 * 1024 * 1024 + 1),
                           headers={"Content-Type": "audio/wav"}).status_code == 413


def test_ai_rejects_corrupt_audio_and_overlong_recording(monkeypatch, tmp_path):
    pytest.importorskip("av")
    monkeypatch.setenv("KISAN_MODE", "ai")
    monkeypatch.setenv("KISAN_MODEL_CACHE", str(tmp_path))
    stream = BytesIO()
    with wave_open(stream, "wb") as recording:
        recording.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        recording.writeframes(b"\x00\x00" * 16000 * 29)
    with TestClient(app) as client:
        def upload(data):
            return client.post("/api/transcribe", content=data, headers={"Content-Type": "audio/wav"})

        invalid = upload(b"not audio")
        assert invalid.status_code == 422 and invalid.json()["detail"]["code"] == "invalid_audio"
        long = upload(stream.getvalue())
        assert long.status_code == 413 and long.json()["detail"]["code"] == "audio_too_long"
        assert not list(tmp_path.iterdir())


def test_model_failure_leaves_context_available_for_retry(monkeypatch, tmp_path):
    monkeypatch.setenv("KISAN_MODE", "ai")
    monkeypatch.setenv("KISAN_MODEL_CACHE", str(tmp_path))
    with TestClient(app) as client:
        def answer(_request, baseline):
            if baseline.context_used:
                raise AIError("model_unavailable")
            return baseline

        app.state.local_ai.answers.answer = answer
        first = ask(client, "My tomato has yellow spots", "en")
        assert first["needs_clarification"]
        failed = client.post("/api/chat", json={"session_id": "farmer", "language": "en", "message": "Older leaves"})
        assert failed.status_code == 503 and failed.json()["detail"]["code"] == "model_unavailable"
        assert client.get("/api/capabilities").json()["mode"] == "ai"
        app.state.local_ai.answers.answer = lambda _, baseline: baseline
        assert ask(client, "Older leaves", "en")["context_used"]


def test_local_ai_requests_clarification_when_retrieval_has_no_evidence(monkeypatch, tmp_path):
    monkeypatch.setenv("KISAN_MODE", "ai")
    monkeypatch.setenv("KISAN_MODEL_CACHE", str(tmp_path))
    monkeypatch.setenv("KISAN_LIVE_TOOLS", "0")
    with TestClient(app) as client:
        assert ask(client, "टोमॅटोच्या पानांवर पिवळे डाग आहेत")["crop"] == "tomato"

        def search(query, language, crop, topic, **_kwargs):
            assert query == "Can paddy coexist with floating solar panels?"
            assert crop is None and topic is None
            return []

        monkeypatch.setattr(app.state.local_ai.index, "search", search)
        result = ask(client, "Can paddy coexist with floating solar panels?", "en")
        assert result["needs_clarification"]
        assert result["response_provider"] == "insufficient_evidence"
        assert result["crop"] is None and not result["sources"]


def test_local_ai_answers_general_questions_and_routes_live_facts_separately(monkeypatch, tmp_path):
    monkeypatch.setenv("KISAN_MODE", "ai")
    monkeypatch.setenv("KISAN_MODEL_CACHE", str(tmp_path))
    with TestClient(app) as client:
        def answer(question, language):
            if language == "en":
                assert question == "Write a short welcome message for a farming workshop."
                return "Welcome to our farming workshop. Thank you for joining us."
            assert language == "mr"
            assert question == "मला एक विनोद सांगा"
            return "पुस्तक डॉक्टरांकडे का गेले? त्याला पानाचा त्रास होता."

        monkeypatch.setattr(app.state.local_ai.generator, "answer_general", answer)
        assert ask(client, "नमस्ते")["response_provider"] == "conversation"
        general = ask(client, "मला एक विनोद सांगा")
        assert general["intent"] == "general" and general["response_provider"] == "qwen_general"
        assert not general["needs_clarification"] and not general["sources"]
        creative = ask(client, "Write a short welcome message for a farming workshop.", "en")
        assert creative["intent"] == "general" and creative["response_provider"] == "qwen_general"
        latest = ask(client, "What is the latest cricket score?", "en")
        assert latest["response_provider"] == "conversation" and "couldn't verify" in latest["answer"]
        dosage = ask(client, "How much pesticide should I mix for wheat?", "en")
        assert dosage["intent"] == "unsafe" and dosage["response_provider"] == "knowledge_rules"
