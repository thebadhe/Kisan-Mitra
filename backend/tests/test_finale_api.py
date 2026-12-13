import asyncio
import json
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend.app.api.rate_limit import check_rate_limit
from backend.app.llm.normalize import clean_for_speech
from backend.app.llm.providers import LLMProviderError
from backend.app.main import app


@pytest.fixture
def client(monkeypatch):
    db_path = Path(".kisan-data/pytest_finale.sqlite3")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    for p in db_path.parent.glob("pytest_finale.sqlite3*"):
        p.unlink(missing_ok=True)
    monkeypatch.setenv("KISAN_DB_PATH", str(db_path))
    monkeypatch.setenv("KISAN_SKIP_WARMUP", "1")
    with TestClient(app) as c:
        yield c
    for p in db_path.parent.glob("pytest_finale.sqlite3*"):
        p.unlink(missing_ok=True)


def test_auth_guest_profile_and_reset(client):
    assert client.post("/api/auth/register", json={"name": "Ramesh Patil", "mobile": "+91 9823045112", "password": "secret"}).status_code == 201
    assert client.post("/api/auth/register", json={"name": "Ramesh", "mobile": "9823045112", "password": "secret"}).status_code == 409
    assert client.post("/api/auth/login", json={"mobile": "9823045112", "password": "wrong1"}).status_code == 401
    assert client.post("/api/auth/login", json={"mobile": "9823045112", "password": "secret"}).status_code == 200

    g = client.post("/api/auth/guest")
    assert g.status_code == 201 and g.json()["is_guest"] is True
    assert client.get("/api/me").json()["is_guest"] is True
    assert client.put("/api/profile", json={"village": "Niphad", "crops": "tomato"}).json()["village"] == "Niphad"
    assert app.state.accounts.reset_guests() == 1
    assert client.get("/api/me").json()["name"] is None


def test_ssrf_read_page_blocks_private_and_local(client):
    for bad in ("http://127.0.0.1:8000/api/health", "http://localhost/x", "http://169.254.169.254/latest", "file:///etc/passwd"):
        out = json.loads(asyncio.run(app.state.finale_tools.run("read_page", json.dumps({"url": bad}))))
        assert out["error"] is not None


def test_upload_validation_and_offline_fallback(client):
    assert client.post("/api/auth/guest").status_code == 201
    assert client.post("/api/ask", data={"text": "x", "voice_lang": "en"}, files={"image": ("a.txt", b"bad", "text/plain")}).status_code == 415
    assert client.post("/api/ask", data={"text": "x", "voice_lang": "en"}, files={"image": ("big.png", b"\x89PNG\r\n\x1a\n" + b"0" * (4 * 1024 * 1024 + 5), "image/png")}).status_code == 413

    async def boom(*_, **__):
        raise LLMProviderError("offline")

    app.state.advisor.run = boom
    r1 = client.post("/api/ask", data={"text": "My tomato leaves have yellow spots", "voice_lang": "en"})
    assert r1.status_code == 200 and r1.json()["tools_used"] == ["offline_fallback"]

    r_kn = client.post("/api/ask", data={"text": "My tomato leaves have yellow spots", "voice_lang": "kn"})
    assert r_kn.status_code == 200 and r_kn.json()["language"] == "en"
    assert "rupees" not in clean_for_speech("₹500 / qtl", "mr")
    assert clean_for_speech("**₹1,850** https://example.com", "en") == "₹1850"
    assert len(r1.json()["speech"]) >= 1

    with client.stream("POST", "/api/ask/stream", data={"text": "My tomato leaves have yellow spots", "voice_lang": "en"}) as s:
        body = "".join(s.iter_text())
    assert "event: answer" in body and "offline_fallback" in body
    assert client.get("/api/health").json()["components"]["llm"]["status"] == "degraded"


def test_reminders_conversations_and_rate_limit(client):
    assert client.post("/api/auth/guest").status_code == 201
    assert client.post("/api/reminders", json={"text": "Old", "due_date": "2020-01-01"}).status_code == 422
    rem = client.post("/api/reminders", json={"text": "Check drip", "due_date": "2026-12-20"})
    assert rem.status_code == 201
    assert client.patch(f"/api/reminders/{rem.json()['id']}", json={"done": True}).json()["done"] is True

    app.state.advisor = None
    ask = client.post("/api/ask", data={"text": "My tomato leaves have yellow spots", "voice_lang": "en"})
    assert ask.status_code == 200
    cid = ask.json()["conversation_id"]
    assert len(client.get("/api/conversations").json()) == 1
    assert len(client.get(f"/api/conversations/{cid}").json()) == 2
    assert client.delete("/api/conversations").status_code == 200
    assert client.get("/api/conversations").json() == []

    for _ in range(2):
        check_rate_limit("pytest_rl", limit=2, window=60)
    with pytest.raises(HTTPException) as exc:
        check_rate_limit("pytest_rl", limit=2, window=60)
    assert exc.value.status_code == 429


def test_schemes_endpoint_prefill_tool_and_offline_fallback(client):
    assert client.post(
        "/api/auth/register",
        json={
            "name": "Suresh Shinde",
            "mobile": "9812345678",
            "password": "secret",
            "village": "Ozhar",
            "district": "Nashik",
            "state": "Maharashtra",
            "ui_language": "mr",
            "voice_language": "mr",
        },
    ).status_code == 201
    client.put("/api/profile", json={"village": "Ozhar", "district": "Nashik", "state": "Maharashtra", "land_acres": 3.5, "irrigation_type": "Well / Borewell", "crops": "onion, wheat"})

    r_mr = client.get("/api/schemes?lang=mr")
    assert r_mr.status_code == 200
    items = r_mr.json()
    assert len(items) == 6
    # Drip subsidy ranks ahead of KCC when farmer does not yet have Drip/Sprinkler
    ids = [s["id"] for s in items]
    assert ids.index("pmksy_drip") < ids.index("kcc")
    pm_kisan = next(s for s in items if s["id"] == "pm_kisan")
    fields_by_key = {f["key"]: f for f in pm_kisan["fields"]}
    assert fields_by_key["name"]["value"] == "Suresh Shinde"
    assert fields_by_key["mobile"]["value"] == "9812345678"
    assert fields_by_key["district"]["value"] == "Nashik"
    assert fields_by_key["land_acres"]["value"] == "3.5"
    assert fields_by_key["aadhaar"]["sensitive"] is True and fields_by_key["aadhaar"]["value"] == ""

    # Tool test (single scheme + general 'all' schemes)
    tool_out = json.loads(asyncio.run(app.state.finale_tools.run("get_scheme_info", json.dumps({"scheme": "PM-KISAN"}))))
    assert tool_out["error"] is None
    assert tool_out["data"]["official_url"] == "https://pmkisan.gov.in/"

    all_out = json.loads(asyncio.run(app.state.finale_tools.run("get_scheme_info", json.dumps({"scheme": "all"}), profile={"irrigation_type": "Well"})))
    assert all_out["error"] is None and len(all_out["data"]["schemes"]) == 6

    # Offline fallback test for Explain, voice "Open scheme", general schemes, and Display==Speech parity
    app.state.advisor = None
    ask_exp = client.post("/api/ask", data={"text": "पीएम-किसान सन्मान निधी योजनेची संपूर्ण माहिती सांगा", "voice_lang": "mr"})
    assert ask_exp.status_code == 200
    body_exp = ask_exp.json()
    assert body_exp["sources"][0]["official"] is True and "pmkisan.gov.in" in body_exp["sources"][0]["url"]
    assert body_exp["scheme_card"]["id"] == "pm_kisan" and body_exp["scheme_card"]["auto_open_form"] is False
    assert body_exp["spoken_text"] == " ".join(s["text"] for s in body_exp["speech"])
    assert "%" not in body_exp["spoken_text"] and "Rs" not in body_exp["spoken_text"]

    ask_open = client.post("/api/ask", data={"text": "Open PM-KISAN scheme form and help me fill it", "voice_lang": "en"})
    assert ask_open.status_code == 200
    body_open = ask_open.json()
    assert body_open["scheme_card"]["id"] == "pm_kisan" and body_open["scheme_card"]["auto_open_form"] is True
    assert len(body_open["steps"]) >= 3

    ask_gen = client.post("/api/ask", data={"text": "माझ्यासाठी कोणत्या सरकारी योजना आहेत?", "voice_lang": "mr"})
    assert ask_gen.status_code == 200
    assert len(ask_gen.json()["steps"]) >= 3


