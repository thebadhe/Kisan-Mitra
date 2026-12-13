# 01 · Project Overview

> **What this document covers:** Plain-language overview of Kisan Mitra, who it serves, what it actually does today, and how the key user journeys map to files and functions in the codebase.

---

## 1. The Problem & Who It Is For

- **Target user:** A farmer in India using a smartphone in the field—often preferring to speak in their regional language rather than type, and possibly having limited comfort with reading long text or navigating complex websites `[code: frontend/public/manifest.webmanifest:4]` `[plan: user persona]`.
- **The everyday problem:**
  1. **Typing friction:** Typing Marathi, Hindi, Kannada, Tamil, Telugu, or Malayalam on a mobile keyboard in bright sunlight is slow.
  2. **Fragmented tools:** Weather forecasts, mandi market prices, government schemes, and crop disease guides live on separate websites and PDFs.
  3. **Unsafe generic AI:** Standard chatbots can hallucinate market prices, suggest specific chemical pesticide dosages without local verification, or stop working completely on weak rural connections `[code: backend/app/llm/prompts.py:38-40]`.

---

## 2. What Kisan Mitra Does Today (Verified Capabilities)

1. **Voice-First & Multilingual Interface:**
   - **3 UI screen languages:** Marathi (`mr`), Hindi (`hi`), and English (`en`) `[code: frontend/src/App.jsx:43]`.
   - **7 voice picker languages:** Marathi, Hindi, English, Kannada (`kn`), Tamil (`ta`), Telugu (`te`), and Malayalam (`ml`) `[code: frontend/src/components/HomeScreen.jsx:32-40]` `[code: backend/app/llm/schemas.py:4]`. *(Note: offline tests cover `mr`/`hi`/`en`; live E2E quality for `kn`/`ta`/`te`/`ml` is `[NOT VERIFIED]`.)*
   - **Hands-free continuous listening** (with client RMS Voice Activity Detection), **push-to-talk**, **barge-in** (tap while speaking to interrupt TTS and listen immediately), and **Type** mode `[code: frontend/src/hooks/useLiveVoice.js:284-509,644-671]`.
2. **Crop Doctor (Photo Inspection):**
   - Browser downscales photos (`<= 1024 px`, `<= 4 MB` JPEG) before upload `[code: frontend/src/utils/imageResize.js:1-27]`.
   - Vision model inspects the image into an internal `VisionObservation` JSON; non-plant or unclear photos are rejected deterministically without guessing `[code: backend/app/llm/vision.py:23-32]` `[code: backend/app/api/ask.py:299-344,382-391]`.
   - `CropDoctorCard` displays detected crop, affected part, symptoms, possible causes, severity/confidence pills, and a WhatsApp share formatter `[code: frontend/src/components/CropDoctorCard.jsx:83-308]`.
3. **Live Farm Tools & Official Grounding:**
   - **Weather (`get_weather`)** via Open-Meteo geocoding & 3-day forecast, plus deterministic field-spray advisories on the home card (`WeatherSummaryCard`) `[code: backend/app/tools/weather.py:9-22]` `[code: frontend/src/components/WeatherSummaryCard.jsx:88-105]`.
   - **Mandi Prices & MSP (`get_mandi_prices`)** via `data.gov.in` AGMARKNET (with stale-date checks and optional Tavily fallback), paired with a verified 15-crop PIB CCEA MSP reference table (`MandiMspCard`) `[code: backend/app/tools/finale_tools.py:401-557]` `[code: backend/app/tools/msp_reference.py:4-139]`.
   - **Agricultural & Scheme Search (`web_search`)** checking a `<1ms` local `.gov.in`/ICAR/PIB feed first, then Tavily India search `[code: backend/app/tools/finale_tools.py:187-191,308-345]`.
   - **Verified Sources:** Server-side `S1..S3` source registry prevents fabricated links and badges `gov.in`, `nic.in`, `ac.in`, and `icar.org.in` domains as `Official` `[code: backend/app/llm/advisor.py:16,25-129]`.
4. **Accounts, Profiles, History & Reminders:**
   - Mobile + password sign-in/sign-up (`scrypt`), plus one-tap **Continue as Guest** (Nashik demo profile) `[code: backend/app/db.py:79-125]`.
   - Farm profile (village, taluka, district, state, acres, irrigation, crops, voice gender/speed/auto-read) `[code: frontend/src/components/ProfileSettingsScreen.jsx:22-73]`.
   - Persistent SQLite conversation threads, uploaded photo ownership check, and farming reminders `[code: backend/app/migrations/002_finale.sql:3-33]`.
5. **Graceful Offline Fallback:**
   - If cloud LLMs fail or `advisor` is unconfigured, `/api/ask` falls back to `_offline_answer`: pre-synced `.kisan-data/live_feed.json` (weather, mandi/MSP, 6 daily advisories) and `ConversationEngine` (`entries.json`, 11 crop/farming rules in `mr`/`hi`/`en`) `[code: backend/app/api/ask.py:105-255]`.
6. **Agronomic Safety Guardrails:**
   - System prompt forbids unverified chemical pesticide names/dosages and early crop destruction, enforces `needs_expert=True` -> KVK referral UI, and `safety.py` blocks chemical dosage queries offline `[code: backend/app/llm/prompts.py:38]` `[code: backend/app/safety.py:3-27]`.

---

## 3. Core Flows & Code Entry Points (Quick Map)

*(Full step-by-step sequence and Mermaid diagrams are in [02-architecture-and-flow.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/02-architecture-and-flow.md).)*

| Journey | Frontend Entry | Backend Endpoint & Key Functions |
| --- | --- | --- |
| **Typed question** | `HomeScreen.jsx` / `ActiveAnswerScreen.jsx` -> `App.jsx:runAsk` -> `api.js:askStream` | `POST /api/ask/stream` (`ask.py:ask_stream` -> `_run_with_fallback` -> `Advisor.run` -> `build_speech`) |
| **Live hands-free voice** | `useLiveVoice.js:startListening` -> `transcribeAudio` -> `onUtterance` -> `speakSegments` | `POST /api/stt` (`speech.py:stt` -> `SpeechToText.transcribe`), `POST /api/ask/stream`, `POST /api/tts` (`speech.py:speak` -> `TTSService.synthesize`) |
| **Photo question (Crop Doctor)** | `resizePlantPhoto` (`imageResize.js`) -> `askStream` (`FormData` image) | `_prepare_ask` (`detect_image_type`) -> `analyze_photo` (`vision.py`) -> `has_real_plant_signal` -> `Advisor.run` -> `CropDoctorCard.jsx` |
| **Price or MSP question** | `ActiveAnswerScreen.jsx` -> `MandiMspCard.jsx` | `FinaleTools.run("get_mandi_prices")` -> `live_feed.get_cached_mandi` -> `data.gov.in` / `_mandi_tavily_fallback` -> `build_mandi_insight` (`msp_reference.py`) |
| **Weather question** | `App.jsx:refreshDashboard` (`WeatherSummaryCard.jsx`) or chat query | `GET /api/dashboard` (`workspace.py:dashboard`) or `FinaleTools.run("get_weather")` (`geocoding.py` + `weather.py`) |
| **Reminder** | Chat prompt or `WeatherSummaryCard.jsx` checkbox | `FinaleTools.run("reminder")` -> `AccountStore.create_reminder` (`db.py:277`); `GET/POST/PATCH /api/reminders` (`workspace.py:124-145`) |

---

## 4. What Is NOT Built Yet (Plain Statement)

- **No Wispr Flow SDK integration** in backend or frontend `[ran: repo search -> 0 matches]`.
- **No measured end-to-end accuracy score or farmer field study** `[NOT VERIFIED]`.
- **No live verification of `kn`/`ta`/`te`/`ml` speech & answers** `[NOT VERIFIED]`.
- **No SMS OTP, push notifications, WhatsApp bot, or IVR phone-call channel** `[plan]`.
