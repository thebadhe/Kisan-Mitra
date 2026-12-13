# 02 · Architecture & End-to-End Flows

> **Diagram export note:** `mmdc` (`mermaid-cli`) is not installed in this environment (`[ran: where.exe mmdc -> INFO: Could not find files]`), so SVG/PNG files in `docs/finale/img/` were **not** generated automatically. All 8 verified Mermaid diagrams are preserved below in GitHub/Mermaid-compatible syntax and can be exported anytime via [mermaid.live](https://mermaid.live/) or `npx @mermaid-js/mermaid-cli`.

---

## 1. End-to-End Flows in the Codebase

### Flow 1: Typed Question
1. **Frontend UI:** Farmer types in `HomeScreen.jsx` (`handleSendText`) or `ActiveAnswerScreen.jsx`, calling `onAsk({ text, source: 'type' })` -> `runAsk` in `App.jsx` `[code: frontend/src/App.jsx:304-405]`.
2. **SSE Request:** `askStream` (`frontend/src/services/api.js:93-137`) posts `FormData(text, voice_lang, conversation_id, detail)` to `POST /api/ask/stream`. If the stream completes without an `answer` event, `App.jsx:388-391` falls back to `askOnce` (`POST /api/ask`).
3. **Backend Validation & Context:** `_prepare_ask` (`backend/app/api/ask.py:258-296`) checks session cookie (`require_user`) and rate limit (`25/60s`). `ask_stream` ensures a row in `conversations` (`store.ensure_conversation`) and loads the last `6` messages (`store.recent_history(conv_id, 6)`) `[code: backend/app/api/ask.py:466-471]` `[code: backend/app/db.py:198-229]`.
4. **AI Reasoning & Tools:** `_run_with_fallback` calls `Advisor.run(...)` (`backend/app/llm/advisor.py:299-410`), which streams `status` SSE events via `on_tool`, runs up to `2` tool-calling rounds (`28s` timeout, `10s` per tool), validates/repairs JSON via `parse_answer`, checks script via `wrong_script`, cleans text via `clean_answer_fields`, and resolves `S1..S3` sources via `resolve_sources`.
5. **Persistence & Playback:** `ask_stream` saves user + assistant rows in `messages` (`store.add_message`), builds `AnswerOut` with `build_speech` (`backend/app/api/ask.py:42-70,484-492`), and emits `event: answer`. If `auto_read` is enabled, `playAnswer` calls `voice.speakSegments(...)` `[code: frontend/src/App.jsx:290-302,360-366]`.

### Flow 2: Voice Question in Live Hands-Free Mode
1. **Mic & VAD Capture:** Tapping the mic calls `voice.handlePrimaryTap` -> `startListening()` (`frontend/src/hooks/useLiveVoice.js:284-473`). Web Audio `AnalyserNode` (`fftSize = 1024`) samples RMS every `50 ms`, calibrates floor for `500 ms`, starts `hearing` after `150 ms` above `max(floor * 3, 0.015)`, stops `MediaRecorder` after `1200 ms` silence (or `25000 ms` max; ignores `< 600 ms` clicks; pauses after `20000 ms` idle).
2. **STT Transcription:** `transcribeAudio` (`frontend/src/services/api.js:139-144`) posts the blob to `POST /api/stt` (`backend/app/api/speech.py:17-35`, rate limit `30/60s`, max `8 MiB` / `28s`). `SpeechToText.transcribe` (`backend/app/speech/stt.py:141-160`) runs `conformer-600m -> sarvam -> whisper` for `mr/hi/kn/ta/te/ml` (or `whisper -> sarvam` for `en`).
3. **Noise Gate & Ask:** `useLiveVoice` drops filler tokens via `isNoiseOrFillerTranscript` (`frontend/src/hooks/useLiveVoice.js:75-86`) and invokes `onUtterance(text)` -> `runAsk({ text, source: 'voice' })`.
4. **Segmented TTS & Auto-Listen Loop:** On `answer`, `speakSegments` (`frontend/src/hooks/useLiveVoice.js:534-634`) loops over `answer.speech`, prefetching `i+1` while playing `i` via `POST /api/tts` (`TTSService.synthesize` in `backend/app/speech/tts.py:251-301`), setting `activeSpeechKey` for UI highlighting (`ActiveAnswerScreen.jsx:408-475`). After the last segment, if `continuousListening` and `voiceSessionActiveRef.current` are true, it waits `700 ms` (`POST_SPEAK_COOLDOWN_MS`) and calls `startListening()` again.

### Flow 3: Photo Question (Crop Doctor)
1. **Client Resize:** Farmer selects a photo in `HomeScreen.jsx` (`handlePhotoPick`) or `ActiveAnswerScreen.jsx`. `resizePlantPhoto` (`frontend/src/utils/imageResize.js:1-27`) scales the longest edge to `1024 px` and exports JPEG at `0.8` quality (`<= 4 MB`).
2. **Upload & Magic-Byte Check:** `askStream` sends `image` in `FormData`. `_prepare_ask` (`backend/app/api/ask.py:276-294`) rejects `> 4 MB` (`HTTP 413`), checks JPEG/PNG/WebP magic bytes via `detect_image_type` (`backend/app/llm/vision.py:35-42`, else `HTTP 415`), and writes `<uuid>.<ext>` under `.kisan-data/uploads/`.
3. **Isolated Vision Gate:** `_run_with_fallback` calls `analyze_photo` (`backend/app/llm/vision.py:80-145`) using `qwen/qwen3.8-27b` (or Gemini fallback) to produce a `VisionObservation` JSON.
4. **Non-Plant Rejection vs. Advisor Context:** If `has_real_plant_signal` is false (`backend/app/api/ask.py:382-391`), it immediately returns `NON_PLANT_PHOTO_COPY` (`kind="clarify"`) without calling `Advisor.run`. Otherwise, `[Plant photo observation JSON: ...]` is appended to the user message for `Advisor.run`, and the UI renders `CropDoctorCard.jsx` above the answer.

### Flow 4: Price or MSP Question
1. **Tool Selection:** `Advisor.run` passes `get_mandi_prices(crop, state, district, market)` schema (`backend/app/tools/finale_tools.py:56-68`). System prompt Rule `h` tells the LLM to translate crop/place names into English.
2. **Cache -> Agmarknet -> Tavily -> PIB MSP:** `FinaleTools.run` checks `live_feed.get_cached_mandi` (`<1 ms`), then SQLite `tool_cache` (`3h` TTL), then `api.data.gov.in` (`3.5s` timeout in chat), marking records older than `MANDI_MAX_AGE_DAYS` (`3` days) as `stale_data` (`backend/app/tools/finale_tools.py:181-208,401-489`). If empty/errored and Tavily is configured, `_mandi_tavily_fallback` extracts explicit `Rs/quintal` prices (`200..60000`). `build_mandi_insight` (`backend/app/tools/msp_reference.py:191-257`) pairs records with the 15-crop PIB CCEA MSP table.
3. **Card Render:** `AnswerOut.mandi_insight` renders `MandiMspCard.jsx` (`Modal Mandi Price`, `Official Govt MSP`, above/below MSP pill, and compact market table).

### Flow 5: Weather Question
1. **Home Dashboard:** On app load, `refreshDashboard()` calls `GET /api/dashboard` (`backend/app/api/workspace.py:148-176`), which reads profile `village/district/state` (or `STATE_CAPITALS[state]`), checks `live_feed.get_cached_weather`, or runs `get_weather`. `WeatherSummaryCard.jsx` computes deterministic field-spray advisories (`computeFieldAdvisory`).
2. **Chat Weather Query:** `Advisor.run` calls `get_weather(location, days)` (`backend/app/tools/finale_tools.py:233-306`). It checks `live_feed.json`, reuses profile `lat`/`lon` when place matches profile, otherwise calls Open-Meteo Geocoding (`geocoding.py:8-14`) and Forecast (`weather.py:9-22`, `timezone="Asia/Kolkata"`), and caches in SQLite (`30 min` TTL) and `live_feed.json`.

### Flow 6: Reminder
1. **Via Voice/Text Chat:** `Advisor.run` calls `reminder(text, due_date="YYYY-MM-DD")` (`backend/app/tools/finale_tools.py:70-72,559-566`), which rejects past dates and inserts into SQLite `reminders` (`store.create_reminder`). When `tools_used` includes `"reminder"`, `App.jsx:357-359` calls `refreshDashboard()`.
2. **Via UI Toggle:** `WeatherSummaryCard.jsx:257-285` renders reminders; toggling a checkbox calls `handleToggleReminder` -> `PATCH /api/reminders/{id}` (`backend/app/api/workspace.py:139-145`).

---

## 2. Verified Diagrams

### Diagram 1: System Architecture
```mermaid
flowchart TB
    subgraph Client["Frontend (React 19 + Vite + Tailwind) [code: frontend/src/]"]
        UI["HomeScreen / ActiveAnswerScreen / CropDoctorCard / MandiMspCard / WeatherSummaryCard"]
        VAD["useLiveVoice.js (MediaRecorder + RMS VAD + Audio playback)"]
        IMG["imageResize.js (<=1024px, <=4MB JPEG)"]
        APIJS["services/api.js (fetch + SSE parser)"]
    end

    subgraph API["FastAPI Backend (uvicorn --workers 1) [code: backend/app/main.py]"]
        ASK["/api/ask & /api/ask/stream (api/ask.py, rate limit 25/60s)"]
        STT_EP["/api/stt (api/speech.py, rate limit 30/60s, <=8MiB/28s)"]
        TTS_EP["/api/tts (api/speech.py, rate limit 40/60s)"]
        AUTH_EP["/api/auth/* & /api/me & /api/profile (api/accounts.py)"]
        WS_EP["/api/conversations, /api/reminders, /api/dashboard, /api/uploads (api/workspace.py)"]
        SYNC["BackgroundFeedSync (hourly/daily -> .kisan-data/live_feed.json)"]
    end

    subgraph Brain["LLM & Safety Layer [code: backend/app/llm/]"]
        VIS["vision.py: analyze_photo -> VisionObservation JSON"]
        ADV["advisor.py: Advisor.run (max 2 tool rounds, 28s timeout, parse_answer, wrong_script)"]
        NORM["normalize.py: clean_answer_fields & build_speech"]
        OFF["ConversationEngine + entries.json (11 offline rules) + _offline_feed_answer"]
    end

    subgraph External["External APIs & Local Models"]
        GROQ["Groq API: gpt-oss-120b (text) & qwen3.8-27b (vision)"]
        GEM["Gemini API: gemini-flash-latest & gemini-flash-lite-latest"]
        TOOLS["FinaleTools: Tavily Search, PublicHTTP read_page, Open-Meteo, data.gov.in AGMARKNET, PIB MSP table"]
        STT_SVC["SpeechToText: Indic Conformer 600M (local CPU) / Sarvam saaras:v3 / Faster Whisper"]
        TTS_SVC["TTSService: Disk cache / (Parler GPU-only) / Sarvam bulbul v4-flash & v3 / gTTS"]
    end

    subgraph Storage["Local Persistence"]
        DB["SQLite WAL (.kisan-data/accounts.sqlite3, 8 tables)"]
        DISK[".kisan-data/uploads/ & .models/tts_cache & .models/hub/"]
    end

    UI --> APIJS
    VAD --> APIJS
    IMG --> APIJS
    APIJS --> ASK
    APIJS --> STT_EP
    APIJS --> TTS_EP
    APIJS --> AUTH_EP
    APIJS --> WS_EP

    STT_EP --> STT_SVC
    TTS_EP --> TTS_SVC
    ASK --> VIS
    VIS --> GROQ
    VIS --> GEM
    ASK --> ADV
    ASK --> OFF
    ADV --> GROQ
    ADV --> GEM
    ADV --> TOOLS
    ADV --> NORM
    SYNC --> TOOLS
    AUTH_EP --> DB
    WS_EP --> DB
    WS_EP --> DISK
    ASK --> DB
    TOOLS --> DB
    TTS_SVC --> DISK
    STT_SVC --> DISK
```

### Diagram 2: Sequence Diagram of One Voice Question
```mermaid
sequenceDiagram
    actor Farmer
    participant Mic as useLiveVoice.js (VAD + MediaRecorder)
    participant UI as ActiveAnswerScreen.jsx
    participant STT as POST /api/stt (stt.py)
    participant Ask as POST /api/ask/stream (ask.py)
    participant Adv as Advisor.run (advisor.py)
    participant Tools as FinaleTools (finale_tools.py)
    participant TTS as POST /api/tts (tts.py)

    Farmer->>Mic: Taps big mic button & speaks
    Mic->>Mic: Calibrate 500ms, speech > max(floor*3, 0.015) for 150ms
    Mic->>Mic: Detect 1200ms silence (min 600ms, max 25000ms)
    Mic->>STT: Upload audio blob (lang=mr|hi|en|kn|ta|te|ml)
    STT-->>Mic: {text, lang, engine, ms}
    Mic->>Mic: Drop noise/filler (isNoiseOrFillerTranscript)
    Mic->>UI: onUtterance(text) -> state = thinking
    UI->>Ask: POST /api/ask/stream (FormData)
    Ask->>Adv: Advisor.run(question, history[-6:], tools)
    Adv->>Tools: Call tool(s) via asyncio.gather (10s/tool timeout)
    Tools-->>UI: SSE event: status {tool, stage}
    Tools-->>Adv: JSON {data, source, as_of_date, error}
    Adv->>Adv: parse_answer, wrong_script check, clean_answer_fields, build_speech
    Adv-->>Ask: Answer + sources + speech segments
    Ask-->>UI: SSE event: answer (AnswerOut)
    loop For each segment i in answer.speech (prefetch i+1)
        UI->>TTS: POST /api/tts {text: seg[i], lang, speaker}
        TTS-->>UI: audio/mpeg or audio/wav (or fallback speechSynthesis)
        UI->>UI: Highlight [data-speech-key=seg[i].key] while playing
    end
    Mic->>Mic: After 700ms cooldown, auto-start listening if hands-free ON
```

### Diagram 3: Fallback Chains (Exact Order & Timeouts in Code)
```mermaid
flowchart LR
    subgraph LLM["LLM Text Chain (providers.py & ask.py)"]
        L1["1. Groq openai/gpt-oss-120b (12s HTTP, 28s loop)"] -->|Error/Timeout| L2["2. Gemini gemini-flash-latest (15s HTTP)"]
        L2 -->|Error/Timeout| L3["3. Gemini gemini-flash-lite-latest (15s HTTP)"]
        L3 -->|LLMProviderError / Timeout| L4["4. _offline_answer: live_feed.json -> ConversationEngine (11 rules)"]
    end

    subgraph STT["STT Chain (stt.py)"]
        S_IN["lang in mr,hi,kn,ta,te,ml"] --> S1["1. Local Indic Conformer 600M (CPU)"]
        S1 -->|Exception| S2["2. Sarvam saaras:v3 (15s HTTP)"]
        S2 -->|Exception| S3["3. Faster Whisper Base (CPU INT8)"]
        S_EN["lang = en"] --> E1["1. Faster Whisper Base (CPU INT8)"]
        E1 -->|Exception| E2["2. Sarvam saaras:v3 (15s HTTP)"]
    end

    subgraph TTS["TTS Chain (tts.py & useLiveVoice.js)"]
        T1["1. Disk Cache (tts_cache/*.mp3|wav)"] -->|Miss| T2["2. Indic Parler-TTS (ONLY if device != cpu, 8.0s timeout)"]
        T2 -->|Skipped on CPU or Timeout| T3["3. Sarvam bulbul:v4-flash (15s, skipped for ml)"]
        T3 -->|Error| T4["4. Sarvam bulbul:v3 (15s)"]
        T4 -->|Error| T5["5. GoogleSpeech gTTS RPC (6s/chunk, 18s total)"]
        T5 -->|HTTP 503| T6["6. Browser window.speechSynthesis"]
    end

    subgraph OFF["Offline Answer Chain (ask.py:105-255)"]
        O1["1. live_feed.json cached weather"] -->|No match| O2["2. live_feed.json mandi + PIB MSP"]
        O2 -->|No match| O3["3. ConversationEngine (entries.json, mr/hi/en)"]
    end
```

### Diagram 4: Photo Diagnosis Flow (Crop Doctor)
```mermaid
flowchart TD
    A["Farmer picks image -> resizePlantPhoto (<=1024px, <=4MB JPEG)"] --> B["POST /api/ask or /api/ask/stream"]
    B --> C{"_prepare_ask: <=4MB & JPEG/PNG/WebP magic bytes?"}
    C -->|No| D["HTTP 413 / 415 error"]
    C -->|Yes| E["Save .kisan-data/uploads/<uuid>.<ext>"]
    E --> F{"advisor & tools available?"}
    F -->|No| G["_offline_answer on text only (no photo analysis)"]
    F -->|Yes| H["analyze_photo (vision.py): Groq qwen/qwen3.8-27b -> Gemini fallback"]
    H --> I["Validate VisionObservation JSON (retry once on ValidationError)"]
    I --> J{"has_real_plant_signal? (crop OR possible_causes OR clear visible_symptoms)"}
    J -->|No| K["Return deterministic NON_PLANT_PHOTO_COPY (kind='clarify') — Vision never guesses"]
    J -->|Yes| L["Append [Plant photo observation JSON] to user prompt -> Advisor.run (gpt-oss-120b)"]
    L --> M["Render CropDoctorCard + Answer with safety rules & KVK escalation"]
```

### Diagram 5: Data Model (Migrations `001_accounts.sql` & `002_finale.sql`)
```mermaid
erDiagram
    farmers ||--o{ logins : "has sessions"
    farmers ||--o{ turns : "legacy turns"
    farmers ||--o{ conversations : "owns"
    farmers ||--o{ reminders : "sets"
    conversations ||--o{ messages : "contains"

    farmers {
        TEXT id PK
        TEXT mobile UNIQUE
        TEXT name
        BLOB salt
        BLOB password_hash
        TEXT profile
        INTEGER history_generation
        INTEGER is_guest
    }
    logins {
        BLOB token_hash PK
        TEXT farmer FK
        INTEGER expires_at
    }
    login_attempts {
        TEXT mobile PK
        INTEGER attempts
        INTEGER expires_at
    }
    turns {
        INTEGER id PK
        TEXT farmer FK
        TEXT question
        TEXT reply
    }
    conversations {
        INTEGER id PK
        TEXT farmer FK
        TEXT title
        TEXT topic
        INTEGER created_at
        INTEGER updated_at
    }
    messages {
        INTEGER id PK
        INTEGER conversation_id FK
        TEXT role
        TEXT text
        TEXT language
        TEXT image_path
        TEXT answer_json
        INTEGER created_at
    }
    reminders {
        INTEGER id PK
        TEXT farmer FK
        TEXT text
        TEXT due_date
        INTEGER done
        INTEGER created_at
    }
    tool_cache {
        TEXT key PK
        TEXT value_json
        INTEGER expires_at
    }
```

### Diagram 6: Authentication & Guest Flow
```mermaid
flowchart TD
    Start["App.jsx loads -> GET /api/me"] --> Check{"Valid kisan_session cookie?"}
    Check -->|Yes| Home["Load Profile + Dashboard + Conversations -> HomeScreen"]
    Check -->|No| Auth["SignInScreen (or #signup -> SignUpScreen)"]
    Auth --> Choice{"User picks path"}
    Choice -->|Sign In| Login["POST /api/auth/login -> check login_attempts (<8/15m) -> scrypt verify"]
    Choice -->|Create Account| Reg["POST /api/auth/register -> validate 10-digit Indian mobile -> scrypt hash -> insert farmer"]
    Choice -->|Continue as Guest| Guest["POST /api/auth/guest -> insert is_guest=1 with Nashik demo profile"]
    Login --> Cookie["Set HttpOnly SameSite=Strict cookie (path=/api, 30d TTL, SHA-256 token_hash in SQLite)"]
    Reg --> Cookie
    Guest --> Cookie
    Cookie --> Home
```

### Diagram 7: Answer Schema & Synchronized Screen/Audio Pipeline
```mermaid
flowchart LR
    LLM["Advisor LLM JSON output"] --> Val["Pydantic Answer.model_validate (context={mode})"]
    Val -->|"kind: chat|answer|advice|clarify"| Clean["clean_answer_fields() (strip URLs, emojis, markdown, commas; replace ₹ with spoken word)"]
    Clean --> Screen["Screen Display Fields: headline, explanation, steps[], context_note, question"]
    Clean --> Build["build_speech(): ordered [{key, text}] for headline, explanation, step-0..N, context, question"]
    Build --> Out["AnswerOut JSON (spoken_text = joined segments)"]
    Out --> Play["ActiveAnswerScreen: plays segment[i] -> highlights matching data-speech-key"]
```

### Diagram 8: Future Scaled Deployment (`[plan]` — FUTURE, NOT BUILT)
```mermaid
flowchart TB
    Users["Farmers (PWA + WhatsApp + IVR) [plan]"] --> CDN["CDN + HTTPS Load Balancer [plan]"]
    CDN --> API["Stateless FastAPI Replicas (multi-worker) [plan]"]
    API --> PG["PostgreSQL Primary + Read Replica [plan]"]
    API --> Redis["Redis (Shared Rate Limiter + Tool/Feed Cache) [plan]"]
    API --> Obj["S3 / Object Storage (Plant Photos & TTS Cache) [plan]"]
    API --> Queue["Task Queue (Redis Streams / Celery) [plan]"]
    Queue --> GPU["GPU Inference Workers (Indic Conformer STT + Indic Parler-TTS) [plan]"]
    API --> Ext["External APIs (Groq/Gemini/Tavily/Open-Meteo/Agmarknet) with Circuit Breakers [plan]"]
```

---

## 3. Manual Screenshot Capture Checklist

Since no live browser screenshots were captured in this offline audit, capture these **6 real screenshots** before presenting (after starting the server and checking `http://localhost:3000`):
- [ ] **Shot 1 (`Sign-in + Guest`):** `SignInScreen` showing +91 mobile input, password, and **Continue as Guest** button.
- [ ] **Shot 2 (`Home Screen`):** Marathi/English Home screen showing `WeatherSummaryCard` (spray advisory) + large mic button + **Crop Photo** button.
- [ ] **Shot 3 (`Voice Active`):** `ActiveAnswerScreen` while speaking or highlighting a Marathi step with `Sources` pill expanded.
- [ ] **Shot 4 (`Crop Doctor`):** `CropDoctorCard` rendered from `crop_images/Wheat.jpg` showing detected crop, severity pill, symptoms, and KVK escalation.
- [ ] **Shot 5 (`Mandi vs MSP`):** `MandiMspCard` showing modal mandi rate vs. official PIB MSP comparison.
- [ ] **Shot 6 (`Profile & Settings`):** `ProfileSettingsScreen` showing farm details, voice language picker (7 languages), and continuous-listening toggle.
