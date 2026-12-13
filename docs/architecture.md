# Architecture

> Full diagrams (all 8 verified Mermaid charts + end-to-end walkthroughs) live in [docs/finale/02-architecture-and-flow.md](finale/02-architecture-and-flow.md).

```mermaid
flowchart LR
    U[Farmer Browser / PWA] -->|Audio blob| STT["POST /api/stt: Conformer 600M -> Sarvam -> Whisper"]
    U -->|Resized photo + text| ASK["POST /api/ask or /api/ask/stream"]
    ASK -->|Image| VIS["analyze_photo (qwen3.8-27b / Gemini) -> VisionObservation JSON"]
    VIS -->|Real plant only| ADV["Advisor.run (gpt-oss-120b -> Gemini fallback)"]
    VIS -->|Non-plant / unclear| REJ["NON_PLANT_PHOTO_COPY (clarify)"]
    ASK -->|Text only| ADV
    ADV <-->|max 2 rounds, 10s/tool| TOOLS["FinaleTools: web_search, get_weather, get_mandi_prices, reminder"]
    TOOLS <--> CACHE["live_feed.json & SQLite tool_cache"]
    ADV -->|Failure / no keys| OFF["_offline_answer: live_feed.json + ConversationEngine (11 rules)"]
    ADV --> NORM["clean_answer_fields + build_speech"]
    NORM --> U
    U -->|SpeechSegment text| TTS["POST /api/tts: disk cache -> Sarvam -> gTTS -> browser voice"]
```

## Key Architectural Decisions

- **Isolated Vision Boundary:** `analyze_photo` outputs only structured `VisionObservation` JSON `[code: backend/app/llm/vision.py:23-32]`; non-plant images are stopped at `has_real_plant_signal` `[code: backend/app/api/ask.py:382-391]`, and `gpt-oss-120b` writes every final reply under one unified safety prompt `[code: backend/app/llm/advisor.py:299-410]` `[code: backend/app/llm/prompts.py:15-45]`.
- **Screen-Audio Synchronization:** `clean_answer_fields` and `build_speech` strip URLs/markdown/emojis, convert `₹` to spoken words, and construct ordered `SpeechSegment` keys (`headline`, `explanation`, `step-0..N`, `context`, `question`) highlighted by `ActiveAnswerScreen.jsx` `[code: backend/app/llm/normalize.py:19-83]` `[code: frontend/src/components/ActiveAnswerScreen.jsx:408-475]`.
- **Resilient Tooling & Security:** `read_page` and `PublicHTTP` enforce DNS `public_ip` checks to block SSRF `[code: backend/app/tools/public_http.py:38-85]` `[test: test_ssrf_read_page_blocks_private_and_local]`; `register_tool_output` / `resolve_sources` prevent invented citations `[code: backend/app/llm/advisor.py:36-129]` `[test: test_b_sources_registry_and_official]`; `msp_reference.py` pins official PIB CCEA MSPs for 15 crops `[code: backend/app/tools/msp_reference.py:4-139]`.
- **SQLite WAL Persistence:** `AccountStore` manages 8 tables across `001_accounts.sql` and `002_finale.sql` (accounts, sessions, login lockouts, conversations, messages, reminders, tool cache, and legacy `turns`) `[code: backend/app/db.py:18-78]` `[code: backend/app/migrations/001_accounts.sql]` `[code: backend/app/migrations/002_finale.sql]`.
