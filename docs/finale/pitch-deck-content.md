# Kisan Mitra — Finale Pitch Deck Content (Slide-by-Slide Text)

> **Build note:** Per instructions, the old Round 2 `.pptx` and `.pdf` in `submission/` were **not** rebuilt automatically. **These slides still need to be built by hand** (in PowerPoint, Google Slides, or Canva) using the slide text, speaker notes, and Mermaid diagram references below. Every claim matches [12-evidence-log.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/12-evidence-log.md).

---

## Slide 1: Title
**Title:** Kisan Mitra (किसान मित्र) — Voice-First Farm Assistant
- Built for Indian smallholder farmers who prefer speaking over typing in regional scripts `[code: frontend/public/manifest.webmanifest:4]`
- Voice-first Q&A + Crop Doctor photo diagnosis + live weather, mandi vs. MSP & reminders `[code: backend/app/api/ask.py]`
- UI in Marathi, Hindi, and English; 7 voice languages configured in picker (`mr`, `hi`, `en`, `kn`, `ta`, `te`, `ml`) `[code: frontend/src/components/HomeScreen.jsx:32-40]`
- **Visual / Diagram to show:** Manual Shot 2 (`HomeScreen`) or brand cover (`maharashtra-fields.jpg`)
- **Speaker note:** *"Good morning. I am presenting Kisan Mitra—a voice-first farming assistant built for Indian farmers using a smartphone in the field."*

---

## Slide 2: The Problem
**Title:** Useful Farm Data Exists. Using It in the Field Is Hard.
- **Typing friction:** Regional-language typing on small phone screens is slow in the field `[plan: problem framing]`
- **Fragmented tools:** Weather forecasts, mandi prices, government schemes, and crop guides sit on separate websites `[plan: problem framing]`
- **AI trust & connectivity gaps:** Generic chatbots can guess wrong pesticide doses, invent mandi prices, or fail when rural internet drops `[code: backend/app/llm/prompts.py:38-40]`
- **Visual / Diagram to show:** Simple 3-column problem layout (Typing / Fragmented Sites / Unsafe Generic AI)
- **Speaker note:** *"A farmer looking at yellow spots on a leaf shouldn't have to type in Marathi across four websites—or trust a chatbot that guesses chemical dosages."*

---

## Slide 3: What Kisan Mitra Does Today
**Title:** One Voice-First Companion for Daily Field Decisions
- **Hands-free voice & Type modes:** Client RMS VAD auto-detects speech/silence (`25s` max) with barge-in and synchronized segment highlighting `[code: frontend/src/hooks/useLiveVoice.js:4-17,661-665]`
- **Crop Doctor photo check:** Client-resized photos (`<=1024 px`, `<=4 MB`) inspect leaves and reject non-plant photos safely `[code: frontend/src/utils/imageResize.js]` `[code: backend/app/api/ask.py:382-391]`
- **Weather, Mandi vs. MSP & Schemes:** Live Open-Meteo spray alerts, `data.gov.in` rates vs. 15-crop PIB CCEA MSPs, and `.gov.in`/ICAR search `[code: backend/app/tools/finale_tools.py:75-106]` `[code: backend/app/tools/msp_reference.py:4-139]`
- **Persistent workspace:** Mobile + password login or one-tap Guest mode, farm profile, chat history, and SQLite reminders `[code: backend/app/migrations/002_finale.sql]`
- **Visual / Diagram to show:** Manual Shot 2 (`HomeScreen`) + Shot 4 (`CropDoctorCard`) + Shot 5 (`MandiMspCard`)
- **Speaker note:** *"Everything—voice, leaf photos, spray weather, mandi vs. MSP, and reminders—lives in one screen that speaks back in short sentences."*

---

## Slide 4: System Architecture
**Title:** Lightweight Frontend, Tool-Grounded Brain & Local Speech
- **Frontend (`React 19 + Vite + Tailwind`):** `useLiveVoice` VAD, `<canvas>` photo resizer, SSE stream client, and bundled Indian fonts `[code: frontend/package.json]`
- **Brain (`FastAPI + Groq gpt-oss-120b`):** Up to 2 parallel tool rounds (`28s` loop cap), Pydantic `Answer` schema, and `build_speech` text-audio sync `[code: backend/app/llm/advisor.py:350-410]`
- **Tools & Cache:** `web_search` (Tavily + `<1ms` `live_feed.json`), `get_weather` (Open-Meteo), `get_mandi_prices` (AGMARKNET + PIB MSP), `reminder` (SQLite) `[code: backend/app/tools/finale_tools.py]`
- **Speech (`STT` & `TTS`):** Local `Indic Conformer 600M` (`mr`/`hi`/`kn`/`ta`/`te`/`ml`) & `Faster Whisper` (`en`), plus cached/cloud TTS `[code: backend/app/speech/stt.py]` `[code: backend/app/speech/tts.py]`
- **Visual / Diagram to show:** **Diagram 1 (System Architecture)** and **Diagram 2 (Voice Sequence)** from [02-architecture-and-flow.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/02-architecture-and-flow.md)
- **Speaker note:** *"We keep screen text and spoken audio identical by building speech segments directly from the cleaned Pydantic `Answer` object."*

---

## Slide 5: Safety & Fallback Engineering
**Title:** Built to Fail Gracefully and Refuse Unsafe Advice
- **Vision isolation:** Vision model (`qwen/qwen3.8-27b`) outputs internal JSON only; `gpt-oss-120b` applies unified safety rules (`needs_expert=True` -> KVK referral, no guessed pesticide doses) `[code: backend/app/llm/vision.py:23-32]` `[code: backend/app/llm/prompts.py:38]`
- **Zero invented prices:** MSPs pinned to official PIB CCEA announcements (15 crops); live mandi records older than 3 days flagged as stale `[code: backend/app/tools/msp_reference.py]` `[code: backend/app/tools/finale_tools.py:482-489]`
- **Multi-tier fallbacks:** Groq -> Gemini Flash -> `_offline_answer` (`live_feed.json` + 11-entry `ConversationEngine`); Indic Conformer -> Sarvam -> Whisper; disk `tts_cache` -> Sarvam -> gTTS -> browser voice `[code: backend/app/llm/providers.py:60-108]` `[code: backend/app/api/ask.py:105-255]`
- **Security:** `scrypt` passwords, `HttpOnly`/`SameSite=Strict` cookies, SSRF IP-pinning in `read_page`, and per-user rate limits `[code: backend/app/tools/public_http.py:38-43]`
- **Visual / Diagram to show:** **Diagram 3 (Fallback Chains)** and **Diagram 4 (Photo Diagnosis Flow)** from [02-architecture-and-flow.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/02-architecture-and-flow.md)
- **Speaker note:** *"The vision model never speaks directly to the farmer—if an image isn't a clear plant, we stop safely and ask for a daylight leaf photo."*

---

## Slide 6: Verification & Honest Limitations
**Title:** Verified Codebase, Measured Build & Honest Gaps
- **What passed today:** Vite production build (`1767` modules in `6.63 s`); all `11` Finale backend tests (`test_ask_redesign.py` + `test_finale_api.py`); mocked server checks (`seq_30` rate-limit 25/60s, `conc_20` in `0.961 s`) `[ran: npm run build, pytest]`
- **Legacy cleanup needed:** `12` older Round 2 tests fail and `test_speech.py` errors because they target deleted `backend.app.ai` or old `/api/chat` `[ran: pytest backend\tests]`
- **Language & offline truth:** Offline tests cover `mr`/`hi`/`en` (`11` demo entries marked `demo_requires_expert_review`); `kn`/`ta`/`te`/`ml` live voice E2E, formal accuracy, and real farmer trials are **NOT VERIFIED** yet `[NOT VERIFIED]`
- **Offline boundaries & theme note:** Cached weather/mandi/advisories, local STT, and `247` cached TTS files work offline; photo diagnosis & uncached TTS require internet. No Wispr Flow SDK is integrated `[ran: repo search -> 0 wispr matches]`
- **Visual / Diagram to show:** Concise Pass / Gap verification table from [12-evidence-log.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/12-evidence-log.md)
- **Speaker note:** *"We want to be clear: all 11 Finale tests and the UI build pass, while 12 legacy Round 2 tests remain to clean up, and we have not run a formal accuracy benchmark or farmer pilot yet."*

---

## Slide 7: Cost, Affordability & Future Roadmap (`[plan]`)
**Title:** Institutional Payers (`[plan]`) & Path to Production
- **Farmer never pays per query (`[plan]`):** Target payers are State Agriculture Departments / KVKs, FPOs / cooperatives, agri-banks/insurers, or capped free tiers backed by caching `[plan]`
- **Built cost savers (`[code]`):** `<1ms` `live_feed.json`, SQLite `tool_cache`, disk `tts_cache`, local CPU STT, and client photo downscaling `[code: backend/app/tools/background_sync.py]` `[code: backend/app/speech/tts.py:248-268]`
- **Next engineering steps (`[plan]`):** Native-speaker benchmark across all 7 languages, KVK agronomist review, WhatsApp & toll-free IVR channels, SMS OTP, and Postgres + Redis + GPU worker scaling `[plan]`
- **Visual / Diagram to show:** **Diagram 8 (Future Scaled Deployment — FUTURE, NOT BUILT)** from [02-architecture-and-flow.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/02-architecture-and-flow.md)
- **Speaker note:** *"Farmers shouldn't pay per AI call—local caching keeps marginal costs low so KVKs, FPOs, or agri-insurers can sponsor access as we add WhatsApp, IVR, and multi-worker scaling."*
