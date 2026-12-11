import asyncio
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.api.workspace import normalize_stored_answer
from backend.app.llm.advisor import parse_answer, register_tool_output, resolve_sources
from backend.app.llm.normalize import build_speech, clean_answer_fields
from backend.app.llm.schemas import Answer, AssistantMessage
from backend.app.main import app
from backend.app.tools.finale_tools import weather_cache_key


def test_a_build_speech_and_cleaning():
    normal = clean_answer_fields(
        Answer(
            kind="advice",
            headline="**Tomato** check https://example.com 1,850",
            steps=["Step one **bold**", "Step two"],
            context_note="Rain today 12 mm on 2026-12-09",
            language="en",
        )
    )
    assert "**" not in normal.headline and "https://" not in normal.headline and "1850" in normal.headline
    sp = build_speech(normal)
    assert [s["key"] for s in sp] == ["headline", "step-0", "step-1", "context"]
    assert [s["text"] for s in sp] == [normal.headline, normal.steps[0], normal.steps[1], normal.context_note]

    clarify = Answer(
        kind="clarify",
        headline="Tell me more.",
        steps=["General step"],
        question="Which crop is it?",
        language="en",
    )
    sp_c = build_speech(clarify)
    assert [s["key"] for s in sp_c] == ["headline", "step-0", "question"]

    detail = Answer.model_validate(
        {
            "kind": "advice",
            "headline": "Full guide",
            "steps": [f"Step {i}" for i in range(8)],
            "language": "en",
        },
        context={"mode": "detail"},
    )
    sp_d = build_speech(detail)
    step_segs = [s for s in sp_d if s["key"].startswith("step-")]
    assert len(step_segs) == 8


def test_b_sources_registry_and_official():
    reg = {}
    errs = []
    out = json.dumps({
        "data": [
            {"title": "KVK Guide", "url": "https://kvk.icar.gov.in/guide", "date": "2026-01-01"},
            {"title": "Blog", "url": "https://farmblog.com/post", "date": "2026-02-01"},
        ],
        "source": "Tavily Search",
        "as_of_date": "2026-12-09",
        "error": None,
    })
    tagged = json.loads(register_tool_output("web_search", out, reg, errs))
    assert tagged["data"][0]["ref"] == "S1"
    assert tagged["data"][1]["ref"] == "S2"
    assert errs == []

    resolved = resolve_sources(["S1", "S999", "S1", "S2"], reg)
    assert [s.ref for s in resolved] == ["S1", "S2"]
    assert resolved[0].official is True
    assert resolved[1].official is False
    assert resolve_sources([], reg) == []


def test_c_validators_by_kind_and_mode():
    with pytest.raises(ValidationError):
        Answer(kind="chat", headline="Hello!", steps=["Do this"], language="en")
    with pytest.raises(ValidationError):
        Answer(kind="clarify", headline="Need info.", question=None, language="en")
    with pytest.raises(ValidationError):
        Answer(kind="advice", headline="Guide", steps=[f"S{i}" for i in range(5)], language="en")
    detail_ok = Answer.model_validate(
        {"kind": "advice", "headline": "Guide", "steps": [f"S{i}" for i in range(8)], "language": "en"},
        context={"mode": "detail"},
    )
    assert len(detail_ok.steps) == 8
    with pytest.raises(ValidationError):
        Answer(kind="answer", headline="x" * 221, language="en")


def test_d_parse_answer_repair_and_fallback():
    calls = []

    async def repair_once(_prompt):
        calls.append(1)
        return json.dumps({"kind": "chat", "headline": "Hello farmer!", "language": "en"})

    ans = asyncio.run(parse_answer("not json", "en", repair_once))
    assert len(calls) == 1 and ans.kind == "chat" and ans.headline == "Hello farmer!"

    calls2 = []

    async def repair_fail(_prompt):
        calls2.append(1)
        return "still bad"

    fb = asyncio.run(parse_answer("Raw fallback answer text", "en", repair_fail))
    assert len(calls2) == 1 and fb.kind == "answer" and fb.steps == [] and "Raw fallback" in fb.headline


def test_e_tool_errors_omits_stale_with_data():
    reg = {}
    errs = []
    stale_env = json.dumps({
        "data": [{"market": "Lasalgaon", "modal": "1800"}],
        "source": "Agmarknet",
        "as_of_date": "2026-12-01",
        "error": "stale_data: newest record is from 2026-12-01",
    })
    register_tool_output("get_mandi_prices", stale_env, reg, errs)
    assert errs == [] and "S1" in reg

    bad_env = json.dumps({"data": None, "source": "Tavily", "as_of_date": "2026-12-09", "error": "ReadTimeout"})
    register_tool_output("web_search", bad_env, reg, errs)
    assert errs == ["web_search"]


def test_f_conversation_loader_converts_old_format():
    old_row = json.dumps({
        "spoken_answer": "Old spoken",
        "display_answer": "First sentence here. More details here.",
        "steps": ["Wash leaves", "Check moisture"],
        "weather_tip": "Rain expected.",
        "sources": [{"title": "ICAR", "url": "https://icar.org.in"}],
        "needs_expert": True,
        "language": "en",
        "tools_used": ["web_search"],
        "conversation_id": 5,
        "message_id": 9,
    })
    norm = normalize_stored_answer(old_row)
    assert norm["kind"] == "advice"
    assert norm["headline"] == "First sentence here."
    assert norm["steps"] == ["Wash leaves", "Check moisture"]
    assert norm["context_note"] == "Rain expected."
    assert [s["key"] for s in norm["speech"]] == ["headline", "step-0", "step-1", "context"]


def test_g_offline_fallback_and_h_weather_cache_key(monkeypatch):
    db_path = Path(".kisan-data/pytest_ask_redesign.sqlite3")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    for p in db_path.parent.glob("pytest_ask_redesign.sqlite3*"):
        p.unlink(missing_ok=True)
    monkeypatch.setenv("KISAN_DB_PATH", str(db_path))
    monkeypatch.setenv("KISAN_SKIP_WARMUP", "1")

    with TestClient(app) as client:
        assert client.post("/api/auth/guest").status_code == 201
        app.state.advisor = None
        r = client.post("/api/ask", data={"text": "My tomato leaves have yellow spots", "voice_lang": "en"})
        assert r.status_code == 200
        body = r.json()
        assert body["kind"] == "answer" and body["headline"] and len(body["speech"]) >= 1
        assert body["spoken_text"] == " ".join(s["text"] for s in body["speech"])

    assert weather_cache_key(20.171, 73.982, 3, "2026-12-09-12") == weather_cache_key(20.174, 73.984, 3, "2026-12-09-12")

    for p in db_path.parent.glob("pytest_ask_redesign.sqlite3*"):
        p.unlink(missing_ok=True)
