# Kisan Mitra · किसान मित्र

Kisan Mitra is a voice-first farming assistant for Indian farmers. It provides a mobile-first React interface in **Marathi (`mr`), Hindi (`hi`), and English (`en`)** (`[code: frontend/src/App.jsx:43]`) and a voice language picker configured for **7 languages (`mr`, `hi`, `en`, `kn`, `ta`, `te`, `ml`)** (`[code: frontend/src/components/HomeScreen.jsx:32-40]`). *(Automated offline tests cover `mr`, `hi`, and `en`; live end-to-end voice testing for `kn`, `ta`, `te`, and `ml` is `[NOT VERIFIED]`.)*

> **Full Finale Documentation Package:** See [docs/finale/00-index.md](docs/finale/00-index.md) for the complete architecture, evidence log, presentation speeches, Q&A bank, scaling analysis, cost model, and demo runbook.

---

## Key Features in This Codebase

- **Voice & Type Interaction:** Client-side RMS Voice Activity Detection (`useLiveVoice.js`) with continuous hands-free listening, push-to-talk, and barge-in, plus a Type fallback (`[code: frontend/src/hooks/useLiveVoice.js]`).
- **Speech-to-Text (`POST /api/stt`):** Local CPU `ai4bharat/indic-conformer-600m-multilingual` for `mr`, `hi`, `kn`, `ta`, `te`, `ml` -> Sarvam `saaras:v3` -> Faster Whisper Base (`[code: backend/app/speech/stt.py:141-160]`).
- **Text-to-Speech (`POST /api/tts`):** Disk cache (`.models/tts_cache`) -> Indic Parler-TTS (skipped on default `tts_device="cpu"`) -> Sarvam `bulbul:v4-flash` / `bulbul:v3` -> `gTTS` -> browser `window.speechSynthesis` fallback (`[code: backend/app/speech/tts.py:251-301]`).
- **Tool-Grounded Advisor (`POST /api/ask`, `POST /api/ask/stream`):** Groq `openai/gpt-oss-120b` with Gemini fallback (`gemini-flash-latest` / `gemini-flash-lite-latest`), calling `web_search` (Tavily + `.kisan-data/live_feed.json`), `get_weather` (Open-Meteo), `get_mandi_prices` (`data.gov.in` AGMARKNET + 15-crop verified PIB CCEA MSP table), and `reminder` (`[code: backend/app/llm/providers.py]`, `[code: backend/app/tools/finale_tools.py]`, `[code: backend/app/tools/msp_reference.py]`).
- **Crop Doctor Photo Inspection:** Client resizes images (`<= 1024 px`, `<= 4 MB` JPEG); `analyze_photo` (`qwen/qwen3.8-27b` / Gemini fallback) returns an internal `VisionObservation` JSON; non-plant images are rejected deterministically without guessing (`[code: backend/app/llm/vision.py]`, `[code: backend/app/api/ask.py:299-391]`).
- **Persistence & Auth:** SQLite WAL (`accounts.sqlite3`, 8 tables via `001_accounts.sql` + `002_finale.sql`) storing `scrypt`-hashed mobile+password accounts, guest accounts, farm profiles, conversation threads, uploaded photos, reminders, and `tool_cache` (`[code: backend/app/db.py]`).
- **Offline Fallback:** Pre-synced `.kisan-data/live_feed.json` + `ConversationEngine` (`11` demo entries in `entries.json` for `mr`/`hi`/`en`) keep cached weather, mandi/MSP, and basic crop checks working when cloud LLMs are unavailable (`[code: backend/app/api/ask.py:105-255]`).

---

## Local Setup & Run (From `.env.example` and `frontend/package.json`)

### 1. Configure Environment Variables
Copy `.env.example` to `.env` in the repository root and add your keys (`GROQ_API_KEY`, `TAVILY_API_KEY`, `GEMINI_API_KEY`, `SARVAM_API_KEY`, `DATA_GOV_IN_API_KEY`) as needed (`[code: .env.example:1-20]`):

```powershell
Copy-Item .env.example .env
```

Key settings in `.env.example`:
- `LLM_TEXT_MODEL=openai/gpt-oss-120b`
- `LLM_VISION_MODEL=qwen/qwen3.8-27b`
- `LLM_FALLBACK_MODEL=gemini-flash-latest`
- `KISAN_DB_PATH=.kisan-data/accounts.sqlite3`
- `MANDI_MAX_AGE_DAYS=3`
- `MAX_UPLOAD_MB=4`
- `ALLOWED_ORIGINS=http://localhost:3000`

### 2. Run Backend (FastAPI + Uvicorn)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

*(For testing, also install `backend\requirements-dev.txt`.)*

### 3. Run Frontend (React 19 + Vite 7)

In a second terminal:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open **http://localhost:3000** (`vite.config.js` proxies `/api` to `http://127.0.0.1:8000`). To build production static assets:

```powershell
npm.cmd --prefix frontend run build
```

> **Note on Docker Compose:** `docker-compose.yml` and `docker-compose.ai.yml` still contain older Round 2 environment variables (`KISAN_MODE=ai`, `llama-server`) and were not tested against the Finale codebase (`[NOT VERIFIED: Finale Docker run]`).

---

## Active Finale API Endpoints (`[code: backend/app/main.py:133-138]`)

| Method & Path | Purpose |
| --- | --- |
| `GET /api/health` | Database, knowledge base, and component status (`llm`, `search`, `mandi`, `live_feed`, `stt_local`, `tts_local`) |
| `GET /api/feed/status` | Sync status and entry counts of `.kisan-data/live_feed.json` |
| `POST /api/auth/register`, `/api/auth/login`, `/api/auth/guest`, `/api/auth/logout` | Mobile + password auth (`scrypt`), guest demo farmer, `kisan_session` cookie |
| `GET /api/me`, `GET/PUT /api/profile` | Current user & farm/voice profile |
| `POST /api/ask`, `POST /api/ask/stream` | Multipart (`text`, `voice_lang`, `conversation_id`, `detail`, optional `image`) returning `AnswerOut` / SSE stream |
| `POST /api/stt` | Multipart (`file`, `lang`) audio transcription (`<= 8 MiB`, `<= 28 s`) |
| `POST /api/tts` | JSON (`text`, `lang`/`language`, `speaker`/`voice_gender`) returning MP3/WAV audio |
| `GET/DELETE /api/conversations`, `GET /api/conversations/{id}`, `GET /api/uploads/{filename}` | Saved threads & owner-scoped photo retrieval |
| `GET/POST /api/reminders`, `PATCH /api/reminders/{id}`, `GET /api/dashboard` | Farming reminders & home weather/reminder summary |

*(Legacy Round 2 routes `/api/chat`, `/api/transcribe`, `/api/capabilities`, `/api/tools`, `/api/languages`, and `/api/session/reset` remain mounted in `main.py`; note `/api/chat` fails when `GROQ_API_KEY` is configured because it calls removed `advisor.answer()`.)*

---

## Verification & Honest Status

- **Frontend build (`npm.cmd --prefix frontend run build`):** PASS (`1767` modules built in `6.63 s`).
- **Finale backend tests (`test_ask_redesign.py` + `test_finale_api.py`):** **11 passed, 0 failed** (`22.77 s`).
- **Full `backend\tests` folder:** **51 passed, 12 failed, 1 collection error** (`test_speech.py` imports deleted `backend.app.ai`, and 12 legacy Round 2 tests fail against refactored Finale endpoints/schemas). See [docs/verification.md](docs/verification.md) and [docs/finale/12-evidence-log.md](docs/finale/12-evidence-log.md).
- **Agronomic & field limits:** Offline knowledge entries carry `demo_requires_expert_review`, formal accuracy benchmarks and real farmer trials have not been run, and there is no Wispr Flow integration in this repository. See [docs/limitations.md](docs/limitations.md).
