# 00 · Kisan Mitra Finale Package Index & One-Page Cheat Sheet

> **Audit date:** 2026-12-12 · Prepared strictly from the codebase, migrations, configs, and test runs in this repository. No unverified numbers, no Round 2 copy-paste, and no secrets.

---

## 1. Tonight's Reading Order (Tired-Developer Priority)

| Order | File | Purpose | Read Time |
| :---: | --- | --- | --- |
| **1** | [11-demo-runbook-and-contingency.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/11-demo-runbook-and-contingency.md) | **Do tonight's pre-demo prep + 10-min morning checklist + stage demo flow** | 4 min |
| **2** | [10-presentation-speech.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/10-presentation-speech.md) | **Word-for-word 5-min, 2-min, and 60-sec speeches + failure recovery lines** | 6 min |
| **3** | [09-judge-qa-bank.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/09-judge-qa-bank.md) | **65 judge Q&As (start with the 15 starred `★` questions)** | 10 min |
| **4** | [pitch-deck-content.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/pitch-deck-content.md) | **7-slide text + speaker notes (slides still need manual build)** | 3 min |
| **5** | [02-architecture-and-flow.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/02-architecture-and-flow.md) | **6 end-to-end code flows + 8 verified Mermaid diagrams + screenshot checklist** | 5 min |
| **6** | [05-strengths-weaknesses-limitations.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/05-strengths-weaknesses-limitations.md) | **Every real gap and exact honest phrasing for judges** | 4 min |
| **7** | [06-production-scaling-and-reliability.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/06-production-scaling-and-reliability.md) | **Concurrency bottlenecks, mocked load numbers, security & `[plan]` scaling** | 4 min |
| **8** | [07-cost-and-affordability.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/07-cost-and-affordability.md) | **Cost formula, official pricing URLs to check, built savers & `[plan]` payers** | 3 min |
| **9** | [01-project-overview.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/01-project-overview.md) | **Plain-language overview & file/function map** | 2 min |
| **10** | [03-tech-stack-and-why.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/03-tech-stack-and-why.md) | **Every library/model: role, rationale, limitation & fallback** | 4 min |
| **11** | [08-future-roadmap.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/08-future-roadmap.md) | **Prioritized post-finale `[plan]` roadmap** | 2 min |
| **Ref** | [12-evidence-log.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/12-evidence-log.md) | **Ground-truth evidence log, all test/build outputs, `NOT VERIFIED` table & spot checks** | Ref |

**Replaced Root / Docs Files:** [README.md](file:///d:/Projects/Hackthon/Kisan-Mitra/README.md), [architecture.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/architecture.md), [limitations.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/limitations.md), and [verification.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/verification.md).

---

## 2. One-Page Finale Cheat Sheet

- **One-liner:** Kisan Mitra is a voice-first farm assistant (`React 19 + FastAPI + SQLite`) combining hands-free regional speech, Crop Doctor photo inspection, live weather & spray advisories, Agmarknet mandi vs. official PIB MSP comparisons, and reminders `[code: backend/app/main.py]` `[code: frontend/src/App.jsx]`.
- **Languages:** **3 UI languages** (`mr`, `hi`, `en`); **7 voice picker languages** (`mr`, `hi`, `en`, `kn`, `ta`, `te`, `ml`). Automated offline tests cover `mr`/`hi`/`en`; `kn`/`ta`/`te`/`ml` live E2E is `[NOT VERIFIED]`.
- **AI & Safety Pipeline:**
  - **Text LLM:** Groq `openai/gpt-oss-120b` (`reasoning_effort="low"`, `12s` timeout) -> Gemini `gemini-flash-latest` -> `gemini-flash-lite-latest` -> `_offline_answer` (`live_feed.json` + 11-entry `ConversationEngine`) `[code: backend/app/llm/providers.py]` `[code: backend/app/api/ask.py:105-255]`.
  - **Vision Gate:** `qwen/qwen3.8-27b` -> Gemini fallback returns internal `VisionObservation` JSON; non-plant/unclear images are rejected deterministically via `NON_PLANT_PHOTO_COPY`; `gpt-oss-120b` writes every final answer with no guessed chemical doses and `needs_expert=True` -> KVK UI `[code: backend/app/llm/vision.py]` `[code: backend/app/llm/prompts.py:38]`.
  - **Screen-Audio Sync:** `clean_answer_fields` + `build_speech` keep displayed text and highlighted `SpeechSegment` audio identical (`₹` -> spoken currency word) `[code: backend/app/llm/normalize.py]`.
- **Tools & Data:** `web_search` (Tavily + `<1ms` `.gov.in`/ICAR `live_feed.json`), `read_page` (SSRF-guarded `PublicHTTP` + `trafilatura`/`pypdf`, background sync only), `get_weather` (Open-Meteo), `get_mandi_prices` (`data.gov.in` + Tavily fallback + 15-crop verified PIB CCEA MSP table), `reminder` (SQLite) `[code: backend/app/tools/finale_tools.py]` `[code: backend/app/tools/msp_reference.py]`.
- **Voice Chains:**
  - **STT (`/api/stt`, `<=8 MiB / 28s`, `30/60s`):** `mr/hi/kn/ta/te/ml`: local `Indic Conformer 600M` -> `Sarvam saaras:v3` -> `Faster Whisper Base`; `en`: `Faster Whisper` -> `Sarvam` `[code: backend/app/speech/stt.py]`.
  - **TTS (`/api/tts`, `40/60s`):** disk `tts_cache` (`247` files) -> *(Parler skipped on `tts_device="cpu"`)* -> `Sarvam bulbul:v4-flash` -> `bulbul:v3` -> `gTTS` -> browser `speechSynthesis` `[code: backend/app/speech/tts.py]`.
- **Security & Limits:** `scrypt` passwords, `HttpOnly`/`SameSite=Strict` 30-day session cookie (`kisan_session`), 8-attempt login lock, 4 MB photo limit, 25 asks/60s rate limit, 8 SQLite WAL tables (`user_version=2`) `[code: backend/app/auth/]` `[code: backend/app/db.py]`.
- **Verified Today (`2026-12-12`):** `vite build` PASS (`1767` modules, `6.63 s`); Finale tests PASS (`11/11`); full `backend/tests`: `51 passed, 12 failed, 1 collection error` (legacy Round 2 test drift); mocked server checks: `seq_30` `1.409 s` (`25x 200`, `5x 429`), `conc_20` `0.961 s` (`20x 200`).
- **Be 100% Honest About:** No Wispr Flow SDK integration; no measured accuracy % or farmer field trial; no KVK agronomist sign-off yet; `kn`/`ta`/`te`/`ml` untested live; photo diagnosis & uncached TTS need internet.
