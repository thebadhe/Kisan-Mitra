# Verification

> **Audit date:** 2026-12-12 · Full tagged record in [docs/finale/12-evidence-log.md](finale/12-evidence-log.md).

## 1. Frontend Build (`2026-12-12`)

- **Command:** `npm.cmd --prefix frontend run build`
- **Result:** **PASS** — Vite `v7.3.8` transformed `1767` modules in `6.63 s` (`dist/index.html` `0.90 kB`, `dist/assets/index-71NN1EtG.js` `429.88 kB`, `dist/assets/index-C6GGE0mn.css` `52.22 kB`) `[ran: npm.cmd --prefix frontend run build -> exit 0]`.

## 2. Backend Tests (`2026-12-12`)

- **Finale Suites (`test_ask_redesign.py` + `test_finale_api.py`):**
  - Command: `.\.venv\Scripts\python.exe -m pytest backend\tests\test_ask_redesign.py backend\tests\test_finale_api.py -v -p no:cacheprovider -W ignore`
  - Result: **11 passed, 0 failed** in `22.77 s` `[ran: pytest Finale subset -> 11 passed]`.
- **Full `backend\tests` Suite:**
  - Command: `$env:KISAN_SKIP_WARMUP='1'; .\.venv\Scripts\python.exe -m pytest backend\tests -p no:cacheprovider --tb=line --continue-on-collection-errors -W ignore -q -rfE`
  - Result: **51 passed, 12 failed, 1 collection error (`test_speech.py`)** in `89.93 s` `[ran: pytest full suite -> 51 passed, 12 failed, 1 error]`.
  - **Failure causes (Round 2 test drift):**
    - `test_speech.py`: `ModuleNotFoundError: No module named 'backend.app.ai'` `[test: test_speech.py]`.
    - `test_api.py` (6 failures): expects old `/api/health` without `"components"` `[code: backend/app/api/health.py:36-48]`, empty `tmp_path` before `tts_cache/` creation `[code: backend/app/speech/tts.py:139]`, and removed `app.state.local_ai` / `/api/transcribe` `[code: backend/app/main.py:40]`.
    - `test_live_tools.py` (4 failures): 3 call legacy `/api/chat` -> broken `advisor.answer(...)` when `.env` sets `GROQ_API_KEY` `[code: backend/app/api/chat.py:40]`; 1 (`test_missing_market_key...`) reads `DATA_GOV_IN_API_KEY` from `.env` via `AppSettings` `[code: backend/app/config.py:16,25]`.
    - `test_startup.py` (2 failures): expects `PRAGMA user_version == 1` (now `2` after `002_finale.sql` `[code: backend/app/migrations/002_finale.sql]`) and old `/api/health` payload `[code: backend/app/api/health.py:36-48]`.

## 3. Mocked Server Micro-Benchmarks (`2026-12-12`)

> **Note:** LLM (`advisor.run`) and external tools were mocked (`return Answer(...)`), measuring **only FastAPI + SQLite + rate-limiter overhead**.

- **Rate-limit check (30 sequential `POST /api/ask`):** `seq_30: 1.409 s`, `codes: {200: 25, 429: 5}` `[ran: mocked sequential 30-request script]`.
- **Concurrency check (20 concurrent `POST /api/ask`, 20 ms async sleep mock):** `conc_20: 0.961 s`, `codes: {200: 20}` `[ran: mocked concurrent 20-request script]`.

## 4. Not Verified in This Offline Audit

- Live external API calls (Groq `gpt-oss-120b` & `qwen/qwen3.8-27b`, Gemini fallback, Tavily, Sarvam STT/TTS, `data.gov.in` AGMARKNET, `gTTS` RPC) `[NOT VERIFIED: offline sandbox]`.
- End-to-end voice recognition & TTS quality in `kn`, `ta`, `te`, `ml`, and noisy-room VAD tuning on demo hardware `[NOT VERIFIED: live multi-language E2E]`.
- Formal accuracy benchmark, local KVK agronomist review, Finale Docker Compose build, and official vendor pricing pages `[NOT VERIFIED: benchmark, expert review, Docker, pricing]`.
