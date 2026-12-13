# 11 · Demo Runbook & Contingency Plan

> **Rule for Demo Day:** Only demonstrate voice languages on stage that you personally verified end-to-end on the demo hardware tonight/tomorrow morning. Automated tests verified offline rules for **Marathi (`mr`)**, **Hindi (`hi`)**, and **English (`en`)** (`[test: test_api.py]`, `[test: test_finale_api.py]`); **Kannada, Tamil, Telugu, and Malayalam** exist in code (`[code: frontend/src/components/HomeScreen.jsx:32-40]`) but are `[NOT VERIFIED]` live.

---

## 1. Timed Live Demo Flow (Target: 2m 45s)

| Time | Step | Exact Action / Input (Tested Languages) | Expected App Behavior (From Code) | Fallback If Step Fails |
| --- | --- | --- | --- | --- |
| **0:00 – 0:20** | **1. Guest Login & Dashboard** | Open app (`http://localhost:3000` or HTTPS URL). Click **Continue as Guest** (`SignInScreen.jsx`), switch screen language to `मराठी` if needed. | Creates guest session with Nashik, Maharashtra profile `[code: backend/app/db.py:112-125]`. `WeatherSummaryCard` loads cached/live Open-Meteo weather + deterministic spray badge `[code: frontend/src/components/WeatherSummaryCard.jsx:88-105]`. | If `/api/dashboard` shows unavailable, point out honest error state and proceed directly to voice/photo. |
| **0:20 – 0:55** | **2. Live Voice Question (`mr` / `hi` / `en`)** | Tap large mic button. Speak in Marathi: **"माझ्या टोमॅटोच्या पानांवर पिवळे डाग पडत आहेत. काय करू?"** *(or Hindi: **"मेरे टमाटर के पत्तों पर पीले धब्बे हैं। मैं क्या करूँ?"**; English: **"My tomato leaves have yellow spots. What should I do?"**)*. | `useLiveVoice` VAD captures speech (max 25s, stops on 1.2s silence) -> `POST /api/stt` runs Indic Conformer 600M (`mr`/`hi`) or Whisper (`en`) -> `/api/ask/stream` shows tool status -> `Answer` plays via TTS with matching segment highlight `[code: frontend/src/hooks/useLiveVoice.js]`. | If mic is denied or room noise corrupts STT: tap **Type** pill (`modeType`) and submit the same text, or tap a sample question chip `[code: frontend/src/components/HomeScreen.jsx:81-91]`. |
| **0:55 – 1:35** | **3. Photo Upload (Crop Doctor)** | Tap **Crop Photo** (`पिकाचा फोटो`), select `crop_images/Wheat.jpg` (or `1.jpg`), optionally ask *"या पिकावर काय समस्या आहे?"*, tap **Diagnose Photo**. | `resizePlantPhoto` scales to `<=1024 px` JPEG (`<=4 MB`) `[code: frontend/src/utils/imageResize.js]`. `analyze_photo` extracts internal `VisionObservation` JSON -> `gpt-oss-120b` writes safe steps + `needs_expert=True` (no guessed pesticide dose) -> renders `CropDoctorCard` + KVK help `[code: backend/app/api/ask.py:367-409]`. | If Groq vision fails, `vision.py` automatically falls back to Gemini Flash `[code: backend/app/llm/vision.py:108-145]`. If offline, explain honestly that photo analysis needs internet while text fallback still works `[code: backend/app/api/ask.py:361-363]`. |
| **1:35 – 2:05** | **4. Mandi Price + Official MSP** | Ask (voice or type): **"आज नाशिक मध्ये कांद्याचा भाव काय आहे?"** *(for live/cached mandi)* or **"आज गव्हाचा हमीभाव (MSP) आणि बाजारभाव किती आहे?"** *(to show PIB MSP comparison on Wheat)*. | `get_mandi_prices` checks `live_feed.json` -> `data.gov.in` -> Tavily fallback -> `build_mandi_insight` renders `MandiMspCard` with modal rate vs. official PIB CCEA MSP (Wheat ₹2610/qtl) `[code: backend/app/tools/msp_reference.py:18-23,191-257]`. | If `data.gov.in` fails/is stale, `MandiMspCard` shows stale badge or official PIB MSP (`Wheat 2610`), never inventing a price `[code: backend/app/tools/finale_tools.py:443-489]`. |
| **2:05 – 2:25** | **5. Small-Talk / Safety Check** | Say/type **"धन्यवाद!"** *(or **"Hello!"**)*, or optionally show a safety guard if time permits: **"टोमॅटोसाठी कोणते कीटकनाशक किती मिली फवारू?"** | Greeting returns `kind: "chat"` (1 polite sentence, no tools) `[code: backend/app/llm/prompts.py:26]`. Chemical dosage question refuses exact dosage and directs to KVK `[code: backend/app/llm/prompts.py:38]` `[code: backend/app/safety.py:3-20]`. | If offline, `ConversationEngine` still answers greetings and blocks pesticide dosage via `safety.py`. |
| **2:25 – 2:45** | **6. Farming Reminder** | Say/type: **"उद्या सकाळी शेताला पाणी देण्याची आठवण लाव."** *(Set a reminder to water the field tomorrow morning.)* Then tap **New Question** / Home to show it saved on `WeatherSummaryCard`. | `Advisor` calls `reminder(text, due_date)` -> inserts into SQLite `reminders` -> `App.jsx:357-359` calls `refreshDashboard()` -> card displays the reminder with checkbox `[code: backend/app/tools/finale_tools.py:559-566]`. | If LLM fails, remind judges that `POST /api/reminders` and checkbox toggling work directly offline via SQLite `[code: backend/app/api/workspace.py:130-145]`. |

---

## 2. Pre-Demo Checklist (Do This Tonight)

- [ ] **Check `.env` keys (without printing secrets):** Verify `GROQ_API_KEY`, `GEMINI_API_KEY`, `TAVILY_API_KEY`, `SARVAM_API_KEY`, and `DATA_GOV_IN_API_KEY` are populated in `.env` (`[code: .env.example:1-6]`) and have remaining free-tier quota/credits.
- [ ] **Verify local model cache:** Confirm `.models/hub/models--ai4bharat--indic-conformer-600m-multilingual` is present (`[ran: present in .models/hub]`). Also check if Faster Whisper (`Systran/faster-whisper-base`) is cached locally if demoing English STT offline.
- [ ] **Refresh `live_feed.json`:** Run `.\.venv\Scripts\python.exe -m backend.app.scripts.sync_live_feed` (`[code: backend/app/scripts/sync_live_feed.py]`) tonight while on good Wi-Fi so weather, mandi, and advisories are fresh for offline fallback.
- [ ] **Pre-generate TTS audio cache:** Run `.\.venv\Scripts\python.exe -m backend.app.scripts.pregenerate_audio` (`[code: backend/app/scripts/pregenerate_audio.py]`) and also play your exact demo answers once tonight so `.models/tts_cache` / `.kisan-data/tts_cache` already holds them.
- [ ] **Reset stale guest clutter:** Run `.\.venv\Scripts\python.exe -m backend.app.scripts.reset_guests` (`[code: backend/app/scripts/reset_guests.py]`) so tomorrow starts with a clean demo slate.
- [ ] **Test HTTPS / Phone Mic:** Remember browsers block `getUserMedia` on plain `http://<LAN-IP>`. Either run on `http://localhost:3000` on your laptop OR verify your hosted HTTPS URL / HTTPS tunnel on the demo phone over mobile data.
- [ ] **Verify live API paths manually:** Start backend + frontend, check `GET /api/health` (`components` should show `"ok"`), and run all 6 demo steps live once (including `crop_images/Wheat.jpg`, live `get_weather`, live `get_mandi_prices`, and each voice language you intend to speak).
- [ ] **Check Groq Vision model slug:** Confirm `qwen/qwen3.8-27b` (`[code: backend/app/config.py:28]`) still responds on Groq tonight; if deprecated, ensure `GEMINI_API_KEY` fallback works or update `LLM_VISION_MODEL` in `.env`.
- [ ] **Record a backup demo video:** Capture a 2–3 minute screen + audio recording of the working flow tonight and store it locally on the presentation laptop.
- [ ] **Pack hardware:** Laptop, charger, demo phone, power bank, USB cable, and mobile hotspot SIM with data.

---

## 3. 10-Minute Morning-Of Checklist (At the Venue)

1. **`[T-10 min]` Network check:** Connect to venue Wi-Fi AND verify your phone mobile hotspot works as an instant backup.
2. **`[T-8 min]` Start backend & frontend:**
   - Terminal 1: `.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`
   - Terminal 2: `npm.cmd --prefix frontend run dev` (serves `http://localhost:3000` `[code: frontend/vite.config.js:10]`) — or open your hosted HTTPS build.
3. **`[T-6 min]` Health probe:** Open `http://localhost:3000/api/health` and confirm `database_available: true`, `knowledge_available: true`, and `components.llm.status == "ok"` `[code: backend/app/api/health.py:19-50]`.
4. **`[T-4 min]` Mic & speaker check:** Allow microphone permission on `localhost`, click **Hear the greeting** (`स्वागत ऐका`), confirm auditorium/laptop volume, and stop playback.
5. **`[T-2 min]` Warm up one voice turn:** Speak one short Marathi test turn so Indic Conformer 600M loads into RAM (`_load_conformer` `[code: backend/app/speech/stt.py:61-104]`) before judges walk up, then tap **New Question** (`नवीन प्रश्न`) for a clean screen.
6. **`[T-0]` Keep ready:** Have `crop_images/Wheat.jpg` & `crop_images/1.jpg` on Desktop/easy picker, and keep your backup video open in a paused media player tab.

---

## 4. Contingency Matrix

| Problem | Detection | Immediate Action |
| --- | --- | --- |
| **Venue Wi-Fi drops** | `HomeScreen` shows Offline or requests time out | Switch laptop to phone hotspot; or let `_offline_answer` answer from `live_feed.json` + `entries.json`. |
| **Groq 429 / 5xx** | Backend logs `LLM provider groq failed` | `LLMClient.chat` automatically uses `gemini-flash-latest` `[code: backend/app/llm/providers.py:64-67]`. |
| **Mic blocked or loud hall** | `mic_denied` / garbled transcript | Tap **Type** mode and submit typed Marathi/Hindi/English prompt. |
| **TTS silent** | No audio plays | Read highlighted text aloud; check laptop mute and `/api/tts` response status. |
| **Laptop crashes / total outage** | App unreachable | Play pre-recorded backup video immediately and narrate over it. |
