# 05 · Strengths, Weaknesses & Limitations

> **Purpose:** Honest self-audit of Kisan Mitra so you never get caught off-guard by a judge or code reviewer. Every item includes exact evidence and a plain-spoken **"How to say this honestly to judges"** line.

---

## 1. Proven Strengths (Backed by Code or Passing Tests)

1. **Synchronized Screen Text & Spoken Audio Pipeline:** `clean_answer_fields` strips URLs/markdown/emojis and replaces `₹` with spoken currency words before `build_speech` generates ordered `SpeechSegment` items (`headline`, `explanation`, `step-0..N`, `context`, `question`), keeping displayed text and highlighted audio identical `[code: backend/app/llm/normalize.py:19-83]` `[test: test_a_build_speech_and_cleaning]`.
2. **Strict Schema Enforcement & JSON Repair:** Pydantic `Answer` enforces mode-specific character and step limits (`normal` vs `detail`) and structural invariants (`chat` cannot carry steps; `clarify` requires a `question`; `advice` requires `>= 1` step), with truncated-JSON salvage, one-shot LLM repair, duplicate-question loop prevention, and wrong-script retry `[code: backend/app/llm/schemas.py:23-77]` `[code: backend/app/llm/advisor.py:203-290,393-406]` `[test: test_c_validators_by_kind_and_mode]` `[test: test_d_parse_answer_repair_and_fallback]`.
3. **Isolated Vision Gate for Plant Photos:** `analyze_photo` extracts a structured `VisionObservation` JSON; non-plant or unclear photos are rejected deterministically via `NON_PLANT_PHOTO_COPY` before reaching the text advisor `[code: backend/app/llm/vision.py:23-32]` `[code: backend/app/api/ask.py:299-344,382-391]`.
4. **Grounded Citations & Official Domain Verification:** `register_tool_output` and `resolve_sources` restrict cited `source_refs` to `S1..S3` returned by real tool calls and flag `.gov.in`, `.nic.in`, `.ac.in`, and `.icar.org.in` domains as `Official` `[code: backend/app/llm/advisor.py:16,25-129]` `[test: test_b_sources_registry_and_official]`.
5. **Mandi Price Validation & Verified PIB MSP Table:** Live `data.gov.in` records are checked for staleness (`MANDI_MAX_AGE_DAYS=3`), and 15 Kharif/Rabi crops are backed by verified PIB CCEA MSP values in code `[code: backend/app/tools/finale_tools.py:481-489]` `[code: backend/app/tools/msp_reference.py:4-139]` `[test: test_e_tool_errors_omits_stale_with_data]`.
6. **Multi-Tier Offline & Provider Fallbacks:** Groq falls back to Gemini (`flash` -> `flash-lite`) and then to `_offline_answer` (`live_feed.json` + `ConversationEngine`); local Indic Conformer 600M STT works offline; disk TTS cache (`247` files) plays offline; upload size/magic-byte checks and SSRF private-IP blocking are verified by tests `[code: backend/app/llm/providers.py:60-108]` `[code: backend/app/api/ask.py:105-255,394-416]` `[test: test_ssrf_read_page_blocks_private_and_local]` `[test: test_upload_validation_and_offline_fallback]`.
7. **Working Frontend Build & Finale API Tests:** `vite build` builds `1767` modules in `6.63 s`, and all `11` Finale tests (`test_ask_redesign.py` + `test_finale_api.py`) pass `[ran: npm run build]` `[ran: pytest]`.

---

## 2. Weaknesses & Honest Limitations (Nothing Hidden)

### A. Testing, Accuracy & Code Hygiene Gaps

| Weakness / Limitation | Evidence | How to Say This Honestly to Judges |
| --- | --- | --- |
| **12 legacy tests fail & `test_speech.py` errors** | `[ran: pytest backend\tests -> 51 passed, 12 failed, 1 error]`. Legacy tests still import deleted `backend.app.ai`, call `/api/chat` -> `advisor.answer` (broken when `GROQ_API_KEY` is set `[code: backend/app/api/chat.py:40]`), assert old `/api/health` keys, or expect `user_version == 1`. | *"All 11 new Finale API tests and our frontend build pass. We also have 12 older Round 2 tests and a legacy `/api/chat` route in the repo that fail against the refactored Finale code—we kept them visible and will clean them up right after the finale."* |
| **No measured end-to-end accuracy benchmark** | `[NOT VERIFIED: accuracy / WER on Finale]`. No automated accuracy suite exists for `gpt-oss-120b`, vision diagnosis, or Indic Conformer 600M on farmer speech. | *"We have not run a formal accuracy benchmark on this Finale build yet, so we don't quote an accuracy percentage. Today we verify structure, safety guardrails, and fallbacks."* |
| **No real farmer user study or KVK review** | `[code: backend/app/offline/knowledge/entries.json:64]` (`demo_requires_expert_review`). `[NOT VERIFIED: user study & expert review]`. | *"No real farmers or KVK agronomists have tested this yet. All 11 offline entries are marked `demo_requires_expert_review`, and local expert validation is step one before any pilot."* |
| **Docker Compose files are still Round 2 era** | `[code: docker-compose.ai.yml:8-15]` passes `KISAN_MODE=ai`, `KISAN_MINILM_FILE`, `llama-server`, which `main.py` no longer initializes (`local_ai = None`). `[NOT VERIFIED: Finale Docker run]`. | *"We run natively via Uvicorn + Vite for the Finale; the Docker Compose files still reflect Round 2 settings and need updating for the new Finale env vars."* |
| **No Wispr Flow integration** | `[ran: Select-String for 'wispr' -> 0 matches]`. | *"We didn't integrate a Wispr Flow SDK; we aligned with the voice-first theme using open Indic Conformer, browser VAD, and multilingual TTS."* |

### B. Language & Speech Limitations

| Weakness / Limitation | Evidence | How to Say This Honestly to Judges |
| --- | --- | --- |
| **4 of 7 voice languages (`kn`, `ta`, `te`, `ml`) are untested live** | `[code: frontend/src/components/HomeScreen.jsx:32-40]` vs `[NOT VERIFIED: kn/ta/te/ml E2E]`. | *"Our code configures 7 languages, and we tested offline rules for Marathi, Hindi, and English, but Kannada, Tamil, Telugu, and Malayalam still need native-speaker testing before we claim they work reliably."* |
| **South Indian fallbacks drop to English in offline/error paths** | `_offline_answer` (`ask.py:223`) and `_build_unusable_photo_answer` (`ask.py:335`) coerce `kn`/`ta`/`te`/`ml` to `"en"`; UI screen supports only `mr`, `hi`, `en` (`App.jsx:43`). | *"Screen UI and offline rules are built for Marathi, Hindi, and English today; the four South Indian languages rely on the online LLM and fall back to English if offline or on a bad-photo prompt."* |
| **Sarvam `bulbul:v4-flash` voice-map bugs (`ml` & `ta`)** | `[code: backend/app/speech/tts.py:41-48]`: `ml` is missing from `SARVAM_V4_VOICES`; `ta` female maps to `kavitha_te_conversation` (a Telugu voice). | *"Looking closely at our Sarvam TTS voice map, Malayalam falls back to v3/gTTS and Tamil female points to a Telugu voice name—two small config fixes we spotted in our code audit."* |
| **Indic Parler-TTS disabled on default CPU; `gTTS` uses unofficial RPC** | `[code: backend/app/config.py:41]` (`tts_device="cpu"`), `[code: backend/app/speech/tts.py:78-122,270]`. | *"On CPU machines we skip Parler-TTS for latency and use Sarvam or gTTS online. gTTS calls Google Translate's web RPC, so production requires paid Sarvam or GPU Parler-TTS."* |
| **No auto language detection & noisy-field VAD untested** | `[code: backend/app/speech/stt.py:119]` requires explicit `lang`; `[code: frontend/src/hooks/useLiveVoice.js:4-17]` fixed RMS thresholds not field-tested in noisy mandis. | *"Farmers pick their voice language once rather than relying on auto-detect, especially since Marathi and Hindi share Devanagari. Our VAD thresholds also need real outdoor noise tuning."* |

### C. Offline, Data, AI & Security Limitations

| Weakness / Limitation | Evidence | How to Say This Honestly to Judges |
| --- | --- | --- |
| **What does NOT work offline** | `[code: backend/app/api/ask.py:105-255,361-363]` `[code: backend/app/speech/tts.py:264-301]`. Photo diagnosis, cloud LLMs, live Tavily/Open-Meteo/Agmarknet, Sarvam, and uncached TTS fail without internet. | *"Offline mode handles saved weather/mandi/advisory snapshots, 11 basic crop topics, local Indic Conformer STT, and cached audio—but Crop Doctor photo diagnosis and brand-new TTS sentences need internet."* |
| **Live external keys not tested in this offline sandbox** | `[NOT VERIFIED: live Groq/Gemini/Tavily/Sarvam/data.gov.in calls]`. Also `qwen/qwen3.8-27b` is a hosted model slug that can change (`vision.py:15-21`). | *"We verify the live keys on the presentation network before our slot, and our Gemini fallback is wired in automatically if Groq changes or rate-limits the vision model."* |
| **Hardcoded PIB MSP table** | `[code: backend/app/tools/msp_reference.py:4-139]` (`Kharif 2026-27`, `Rabi 2027-28`, 15 crops). | *"We pin official PIB CCEA MSPs in code so the LLM never guesses them, which means we must update that table after each new Cabinet MSP announcement."* |
| **Prompt-injection & LLM non-determinism** | `[code: backend/app/llm/prompts.py:45]` (`Rule n` warns against untrusted web text, but snippets from `web_search` still enter the LLM context). | *"Prompt rules and source-ref validation reduce risk, but web snippets still enter the LLM context—so prompt injection cannot be guaranteed 0% by prompts alone."* |
| **Third-party LLM/API privacy & no consent flow** | `[code: backend/app/llm/providers.py:10-11]` `[code: backend/app/tools/finale_tools.py:329]`. Question text, farm profile, and resized photos go to Groq/Gemini; free tiers may log/train on data. | *"Today this runs on demo/test data only. Before onboarding real farmers, we need an explicit regional-language consent screen and paid zero-data-retention API agreements."* |
| **Single-process rate limiter & SQLite write lock** | `[code: backend/app/api/rate_limit.py:6-23]` (`_BUCKETS` in RAM); `[code: backend/app/db.py:73]` (`timeout=5s`). | *"The prototype runs as one Uvicorn process with SQLite WAL and an in-memory rate limiter. Multi-server scaling requires Postgres, Redis, and GPU speech workers."* |
| **HTML meta tag typo** | `[code: frontend/index.html:10]` omits Malayalam (`6` listed vs `7` in `HomeScreen.jsx`). | *(Minor doc cleanup item.)* |
