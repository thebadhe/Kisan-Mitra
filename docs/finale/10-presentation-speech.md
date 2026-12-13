# 10 · Presentation Speech (Word-for-Word Scripts)

> **How to use this document tonight:** Read the **5-minute version** out loud twice, then practice the **2-minute** and **60-second** versions with a timer. Do not memorize robotic prose—short sentences are written here so you can breathe, pause, and recover cleanly if live Wi-Fi or a mic glitches.
>
> **Strict honesty rule:** Every fact spoken below comes directly from [12-evidence-log.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/12-evidence-log.md). Do not add unmeasured accuracy percentages, user counts, or Wispr Flow integration claims.

---

## 1. Safe Numbers & Facts Cheat Sheet (Only What You Can Defensibly Quote)

| Safe Fact / Number | Exact Phrasing to Use | Evidence |
| --- | --- | --- |
| **Voice languages in code** | "Seven voice languages in the picker: Marathi, Hindi, English, Kannada, Tamil, Telugu, and Malayalam—and three UI screen languages: Marathi, Hindi, and English." *(Add honestly: Marathi, Hindi, and English have automated offline tests; South Indian voice E2E needs live native-speaker checks.)* | `[code: frontend/src/components/HomeScreen.jsx:32-40]` `[code: backend/app/llm/schemas.py:4]` `[NOT VERIFIED: South Indian live E2E]` |
| **Tools in Finale brain** | "Four live tools available to the advisor—web search, weather, mandi prices, and reminders—plus an internal page reader for background sync." | `[code: backend/app/tools/finale_tools.py:75-125]` |
| **Verified MSP table** | "Official Government of India MSPs for 15 Kharif and Rabi crops from PIB CCEA announcements, alongside 5 non-MSP crops for Agmarknet lookup." | `[code: backend/app/tools/msp_reference.py:4-139]` |
| **Photo upload limits** | "Browser resizes photos up to 1024 px and 4 MB max before upload; backend validates magic bytes for JPEG, PNG, and WebP." | `[code: frontend/src/utils/imageResize.js:1-24]` `[code: backend/app/api/ask.py:277-289]` |
| **Audio upload limits** | "Up to 8 MiB and 28 seconds per audio utterance; client stops recording at 25 seconds." | `[code: backend/app/config.py:61-62]` `[code: frontend/src/hooks/useLiveVoice.js:12]` |
| **Rate limits (per user)** | "Per-process limits: 25 ask requests, 30 STT requests, and 40 TTS requests per 60 seconds; 8 failed logins per 15 minutes." | `[code: backend/app/api/ask.py:260]` `[code: backend/app/api/speech.py:21,42]` `[code: backend/app/auth/security.py:4-5]` |
| **SQLite persistence** | "8 SQLite tables in WAL mode storing accounts, sessions, conversations, messages, reminders, and tool cache." | `[code: backend/app/db.py:54]` `[ran: sqlite3 table check -> 8 tables]` |
| **Offline knowledge base** | "11 offline crop/farming knowledge entries in Marathi, Hindi, and English, plus pre-synced weather/mandi/advisory snapshots in `live_feed.json`." | `[ran: entries.json count -> 11]` `[code: backend/app/api/ask.py:105-255]` |
| **Pre-cached TTS audio** | "Disk TTS cache (`.kisan-data/tts_cache` currently holds 247 pre-generated audio files)." | `[ran: Get-ChildItem .kisan-data/tts_cache -> 247]` |
| **Build & test status** | "Frontend Vite production build passed (1767 modules in 6.63 s). All 11 Finale-specific backend tests passed (`test_ask_redesign.py` + `test_finale_api.py`). Full legacy test folder has 51 passing, 12 stale/failing, and 1 broken import (`test_speech.py`)." | `[ran: npm run build]` `[ran: pytest]` |
| **Accuracy / User study** | **"We have not run a formal accuracy benchmark or a real farmer field study yet."** *(Never invent a %.)* | `[NOT VERIFIED: accuracy / user study]` |

---

## 2. Five-Minute Presentation Speech (Full Finale Version)

> **Total time:** 5:00  
> **Visuals:** Pitch deck slides + live app on phone/laptop.

### `[0:00 – 0:45]` 1. The Problem & Who It Is For
*(Show Problem Slide / Title)*

"Good morning, judges. I am building **Kisan Mitra**—a voice-first farming assistant for Indian farmers using a smartphone in the field." `[code: frontend/public/manifest.webmanifest:4]`

*(Pause 1 second.)*

"Think about a smallholder farmer standing in a field with yellow spots on a tomato leaf, or checking whether it will rain before spraying. They have three problems today:
First, typing in Marathi or Hindi on a small phone keyboard is slow, especially if reading or typing is hard. `[plan: problem framing]`
Second, the information they need is scattered—weather on one site, mandi prices on Agmarknet, and crop advice in long PDFs. `[plan: problem framing]`
Third, generic AI chatbots can invent mandi prices, guess wrong pesticide doses, or fail completely when rural internet drops." `[code: backend/app/llm/prompts.py:38-40]`

### `[0:45 – 1:15]` 2. What Kisan Mitra Does Today
*(Show Architecture Diagram 1 from `02-architecture-and-flow.md`)*

"Kisan Mitra brings four things into one voice-first loop:
One: hands-free voice questions with automatic pause detection, or push-to-talk and typing. `[code: frontend/src/hooks/useLiveVoice.js:334-472]`
Two: Crop Doctor photo inspection, where a farmer attaches a plant photo and gets structured, safe next steps. `[code: backend/app/llm/vision.py:23-32]` `[code: frontend/src/components/CropDoctorCard.jsx]`
Three: live weather, live mandi prices compared against official Government of India MSPs, and verified web search from `.gov.in` and ICAR sources. `[code: backend/app/tools/finale_tools.py:75-106]` `[code: backend/app/tools/msp_reference.py:4-139]`
Four: farming reminders and conversation history saved in SQLite." `[code: backend/app/migrations/002_finale.sql:3-33]`

### `[1:15 – 2:45]` 3. Live Demo & Narration
*(Switch to the live app; keep backup video / offline mode ready)*

- **`[1:15 – 1:35]` Login / Home & Weather Card:**
  "I can sign in with a mobile number and password, or tap **Continue as Guest**, which opens a pre-configured Nashik demo profile. `[code: backend/app/db.py:112-125]` Right on the home screen, the dashboard checks local weather and shows a deterministic spray advisory—for example, whether rain risk means holding foliar sprays today." `[code: frontend/src/components/WeatherSummaryCard.jsx:88-105]`

- **`[1:35 – 2:05]` Live Voice Question (Marathi):**
  "Let me tap the big microphone button and ask in Marathi: *'माझ्या टोमॅटोच्या पानांवर पिवळे डाग पडत आहेत. काय करू?'* *(My tomato leaves have yellow spots. What should I do?)*"
  *(While `tools` status pill animates):*
  "Notice the live progress status—the frontend sends the recorded audio to `/api/stt`, routes it through our local AI4Bharat Indic Conformer 600M model, and streams the answer back over Server-Sent Events via `/api/ask/stream`." `[code: backend/app/speech/stt.py:84-157]` `[code: backend/app/api/ask.py:456-511]`
  *(When answer plays aloud):*
  "The screen text and spoken audio are built from the exact same cleaned segments, so each step highlights as it is read aloud. And notice: no guessed chemical dosage—it recommends safe field checks and consulting a Krishi Vigyan Kendra." `[code: backend/app/llm/normalize.py:49-83]` `[code: backend/app/llm/prompts.py:38]`

- **`[2:05 – 2:30]` Crop Doctor Photo Upload:**
  "Now I tap **Crop Photo**, pick a leaf photo (`crop_images/Wheat.jpg` or `1.jpg`), and tap **Diagnose Photo**. `[code: frontend/src/components/HomeScreen.jsx:71-75]` The browser resizes it to 1024 pixels before upload. `[code: frontend/src/utils/imageResize.js:1-12]` Importantly, the vision model never talks directly to the farmer. It outputs an internal JSON observation—and if someone uploads a non-plant image, we reject it deterministically without guessing." `[code: backend/app/llm/vision.py:23-32]` `[code: backend/app/api/ask.py:382-391]`

- **`[2:30 – 2:45]` Mandi vs. MSP & Reminder:**
  "Finally, if I ask for today's onion or wheat rate, the price card compares live Agmarknet mandi rates—when available—against our verified PIB CCEA MSP table, and shows the source and date." `[code: backend/app/tools/msp_reference.py:4-139]` `[code: frontend/src/components/MandiMspCard.jsx]`

### `[2:45 – 3:45]` 4. How It Works & Why These Choices
*(Show Fallback Chains Diagram 3 from `02-architecture-and-flow.md`)*

"Under the hood, we designed for **safety and fallback resilience**:
- **Brain:** Primary reasoning runs on Groq `openai/gpt-oss-120b` with low reasoning effort for voice speed, falling back to Gemini Flash if Groq fails or hits rate limits, and falling back to our offline engine + pre-synced `live_feed.json` if internet fails completely." `[code: backend/app/llm/providers.py:40-88]` `[code: backend/app/api/ask.py:394-416]`
- **Speech:** "For Indian languages (`mr`, `hi`, `kn`, `ta`, `te`, `ml`), `/api/stt` tries local Indic Conformer 600M first, then Sarvam `saaras:v3`, then Faster Whisper. `[code: backend/app/speech/stt.py:141-159]` For TTS, it checks our disk cache first, then Sarvam Bulbul, then gTTS, and finally browser speech synthesis." `[code: backend/app/speech/tts.py:251-301]` `[code: frontend/src/hooks/useLiveVoice.js:30-70]`
- **Security & Auth:** "Why mobile and password instead of SMS OTP today? Because Indian DLT SMS registration takes time and costs per OTP; password hashing with `scrypt` plus guest login lets us demo safely and add SMS OTP at pilot stage. `[code: backend/app/auth/security.py:12-13]` `[plan: SMS OTP]` And our `read_page` tool pins public IPs and blocks private/localhost ranges to stop SSRF attacks." `[code: backend/app/tools/public_http.py:38-43]` `[code: backend/app/tools/finale_tools.py:348-354]`

### `[3:45 – 4:30]` 5. Honest Limitations
*(Show Limitations Slide — speak calmly and directly)*

"We want to be completely honest about where this prototype stands today:
- **Tests:** All 11 new Finale API and redesign tests pass, and the Vite build passes. However, 12 older Round 2 tests fail and `test_speech.py` errors because they still target deleted Round 2 modules. `[ran: pytest -> 51 passed, 12 failed, 1 error; 11/11 Finale passed]`
- **Languages:** The code supports 7 voice languages, but we have not run live native-speaker tests for Kannada, Tamil, Telugu, or Malayalam, nor have we measured a formal accuracy benchmark or run a real farmer field trial yet. `[NOT VERIFIED: South Indian E2E, accuracy, field trial]`
- **Offline limits:** Offline mode handles cached weather, cached mandi/MSP data, and 11 basic crop entries in Marathi, Hindi, and English, plus local STT—but vision diagnosis and uncached TTS audio require internet." `[code: backend/app/api/ask.py:215-255]` `[code: backend/app/speech/tts.py:264-301]`
- **Wispr Flow:** "We did not integrate a Wispr Flow SDK in this repo; our project aligns with the voice-first theme using open Indic Conformer and browser/server audio." `[ran: repo search -> 0 wispr references]`

### `[4:30 – 5:00]` 6. What Is Next & Closing
*(Show Future Roadmap Slide)*

"Next `[plan]`, we want to:
1. Run native-speaker evaluations across all 7 languages and build a measured question benchmark.
2. Add WhatsApp and IVR phone-call access for farmers without smartphones, plus SMS OTP.
3. Move from single-process SQLite to Postgres, Redis rate limiting, and dedicated GPU STT/TTS workers for scale.
4. Partner with Krishi Vigyan Kendras and FPOs to validate advice and review regional terminology.

Kisan Mitra is a practical, honest step toward voice-first agricultural help that respects safety, sources, and farmer reality. Thank you—I am ready for your questions."

---

## 3. Two-Minute Presentation Speech (Tight Judge Slot)

> **Total time:** 2:00

- **`[0:00 – 0:25]` Problem & User:**
  "Hi, I'm presenting **Kisan Mitra**, a voice-first farm assistant built for Indian farmers who prefer speaking over typing in regional scripts. Today, farmers face three walls: regional typing is slow, weather/mandi/scheme data lives on separate sites, and generic AI can invent prices or unsafe chemical doses." `[code: backend/app/llm/prompts.py:38-40]`

- **`[0:25 – 1:10]` Live Demo:**
  "In the app, a farmer signs in or taps **Continue as Guest** `[code: backend/app/db.py:112-125]`. On the home screen they see local weather spray guidance and reminders `[code: frontend/src/components/WeatherSummaryCard.jsx]`. They tap the big mic, ask a Marathi crop question—our VAD records the speech, `/api/stt` runs local Indic Conformer 600M `[code: backend/app/speech/stt.py:143-152]`, and `/api/ask/stream` runs `gpt-oss-120b` with live tools (`get_weather`, `get_mandi_prices`, `web_search`, `reminder`) `[code: backend/app/tools/finale_tools.py:75-106]`. The answer plays back with synchronized segment highlighting `[code: backend/app/llm/normalize.py:70-83]`. They can also upload a plant photo—an internal vision step extracts structured JSON observations `[code: backend/app/llm/vision.py:23-32]`, and the text model writes safe, KVK-escalated guidance with zero guessed pesticide doses." `[code: backend/app/llm/prompts.py:38]`

- **`[1:10 – 1:40]` Architecture & Resilience:**
  "Every layer has a fallback: Groq falls back to Gemini Flash and then to an offline `live_feed.json` + rule engine `[code: backend/app/api/ask.py:394-416]`; local STT falls back to Sarvam or Whisper `[code: backend/app/speech/stt.py:143-146]`; TTS caches to disk and falls back through Sarvam, gTTS, and browser voices `[code: backend/app/speech/tts.py:264-301]`. Prices pair live Agmarknet data with a verified 15-crop PIB MSP table `[code: backend/app/tools/msp_reference.py:4-139]`."

- **`[1:40 – 2:00]` Honest Limits & Roadmap:**
  "To be upfront: our 11 Finale tests and Vite build pass, while 12 legacy Round 2 tests still need cleanup `[ran: pytest]`. We have 7 voice languages in code, but South Indian languages and field accuracy are not benchmarked yet `[NOT VERIFIED: kn/ta/te/ml E2E & accuracy]`. Next `[plan]`, we're adding native-speaker evaluation, WhatsApp/IVR access, and multi-worker scaling. Thank you!"

---

## 4. Sixty-Second Elevator Pitch

> **Total time:** 1:00

- **`[0:00 – 0:15]`** "Kisan Mitra is a voice-first farm assistant for Indian farmers. Instead of typing in regional scripts across fragmented websites, a farmer speaks a question or snaps a plant photo and hears a grounded answer in their language." `[code: frontend/src/hooks/useLiveVoice.js]` `[code: backend/app/api/ask.py]`
- **`[0:15 – 0:35]`** "Behind the mic, local AI4Bharat Indic Conformer 600M transcribes Indian speech `[code: backend/app/speech/stt.py:84-152]`, `gpt-oss-120b` calls live Open-Meteo weather, Agmarknet mandi prices with verified PIB MSP comparisons, Tavily official search, and SQLite reminders `[code: backend/app/tools/finale_tools.py:75-106]`. A separate vision step reads plant photos into JSON so the safety-prompted text model never guesses chemical dosages `[code: backend/app/llm/vision.py:23-32]` `[code: backend/app/llm/prompts.py:38]`."
- **`[0:35 – 0:50]`** "Every layer falls back gracefully—to Gemini, disk TTS cache, and an offline `live_feed.json` + rule engine when connectivity drops `[code: backend/app/api/ask.py:105-255,394-416]`."
- **`[0:50 – 1:00]`** "All 11 Finale tests and the frontend build pass `[ran: pytest, vite build]`. Next `[plan]` is native-speaker evaluation across all 7 languages and KVK/FPO pilots. Thank you."

---

## 5. Failure Recovery Lines (Read Calmly If Something Breaks Live)

| Failure Scenario | What You Do | Exact Spoken Line |
| --- | --- | --- |
| **Venue Wi-Fi drops completely** | Switch to Type mode or let `_offline_answer` trigger; show `live_feed.json` cached weather/mandi/MSP + offline crop advice. | *"Looks like the venue Wi-Fi just dropped—which is actually a real test of rural connectivity. Notice Kisan Mitra automatically falls back to our pre-synced `live_feed.json` and offline knowledge engine so the farmer still gets saved weather, verified MSP rates, and crop checks."* `[code: backend/app/api/ask.py:105-255]` |
| **Microphone permission blocked or noisy room causes bad STT** | Tap **Type** mode pill (`modeType`) or re-tap mic; type the Marathi/English prompt directly. | *"In a noisy auditorium, browser mic capture or STT can pick up room noise. I'll switch cleanly to Type mode—every screen works identically by text too."* `[code: frontend/src/components/ActiveAnswerScreen.jsx]` |
| **Groq rate-limited or timeout** | Let `LLMClient.chat` switch to `gemini-flash-latest` or `_offline_answer`. | *"Our primary Groq endpoint just timed out/hit a limit, and you can see the backend automatically fails over to Gemini Flash—or offline rules if all cloud LLMs are unreachable."* `[code: backend/app/llm/providers.py:60-108]` |
| **Live answer takes >10 seconds** | Point to the streaming tool-status badge (`"Checking local weather..."`, `"Searching farming guides..."`). | *"While it fetches live sources, notice the SSE status indicator—it tells the farmer which tool is running so they don't think the app froze."* `[code: frontend/src/locales/liveVoice.js:252-261]` `[code: backend/app/api/ask.py:475-476]` |
| **TTS audio does not play** | Read the highlighted text on screen; note browser fallback / cached audio. | *"The online TTS service didn't return audio here, so the app keeps the structured answer readable on screen and falls back to browser speech synthesis if a matching system voice is installed."* `[code: frontend/src/hooks/useLiveVoice.js:30-70,606-610]` |
| **Live demo completely frozen** | Switch tab to pre-recorded backup demo video. | *"Our live network is blocked right now, so let me play the recorded backup capture of the exact same flow running locally."* `[plan: backup video]` |
