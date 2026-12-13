# 07 · Cost Structure & Farmer Affordability

> **Strict Numbers Policy:** We did **not** fetch raw HTML pricing pages directly in this offline audit (`search_web` returned search summaries only). Therefore, per-unit vendor prices below are left as blanks (`NOT VERIFIED`) with exact official URLs to check before quoting any rupee/dollar number to judges.

---

## 1. Per-Question Cost Formula (Derived Directly From Code)

Every call path in `/api/ask`, `/api/stt`, and `/api/tts` maps to the following unit-cost formula:

```text
cost_per_question =
    (LLM_input_tokens  × price_per_input_token)
  + (LLM_output_tokens × price_per_output_token)
  + (vision_calls      × price_per_vision_call)      [only when image attached]
  + (tavily_credits    × price_per_search_credit)    [only on live_feed + tool_cache miss]
  + (stt_seconds       × price_per_stt_second)       [0 when local Indic Conformer/Whisper succeeds]
  + (tts_characters    × price_per_tts_char)         [0 when tts_cache hits or gTTS/browser used]
  + (monthly_hosting_cost / monthly_questions)
```

### Which Code Paths Can Cost Money vs. Which Are Zero-API-Cost Today

| Component | Code Path | API Cost Today | Free / Local Today? | Risk of Current Free Setup |
| --- | --- | --- | --- | --- |
| **Text LLM** (`gpt-oss-120b` / `gemini-flash`) | `backend/app/llm/providers.py:45-108` | Paid per token after free tier | Free tier (with `.env` keys) | Tight RPM/RPD/TPM caps; free-tier prompts may be used to improve vendor models (`Gemini` / `Groq` terms). |
| **Vision** (`qwen/qwen3.8-27b` / `gemini-flash`) | `backend/app/llm/vision.py:80-145` | Paid per image/token after free tier | Free tier | Hosted model slugs can deprecate (`vision.py:16-21`). |
| **Web Search** (`Tavily`) | `backend/app/tools/finale_tools.py:308-345` | Paid per credit after free quota | Researcher free tier (check monthly cap) | Monthly credit exhaustion falls back to `live_feed.json` (6 static+daily topics). |
| **STT** (`Indic Conformer` -> `Sarvam` -> `Whisper`) | `backend/app/speech/stt.py:141-160` | **Zero** on local CPU path; per-second if Sarvam fallback triggers | Local Indic Conformer & Whisper run on CPU | CPU contention under concurrent users; hosting needs enough RAM/CPU (`Indic Conformer 600M`). |
| **TTS** (`tts_cache` -> `Sarvam` -> `gTTS`) | `backend/app/speech/tts.py:251-301` | **Zero** on disk cache or `gTTS`; per-character on Sarvam `bulbul` | Disk cache (`247` files) + `gTTS` free | `gTTS` uses an unofficial Google Translate RPC that can rate-limit or break without notice; Sarvam costs per character after trial credits. |
| **Weather** (`Open-Meteo`) | `backend/app/tools/weather.py:5-22` | **Zero** for non-commercial prototype | Key-free non-commercial API | **Commercial/production use requires a paid Open-Meteo license** or switching to IMD. |
| **Mandi Prices** (`data.gov.in` + `PIB MSP`) | `backend/app/tools/finale_tools.py:401-489`, `msp_reference.py` | **Zero** API fee | Free `data.gov.in` key + static PIB table | Upstream `data.gov.in` availability and record freshness vary by mandi/commodity. |
| **Database & File Store** (`SQLite` + disk) | `backend/app/db.py`, `.kisan-data/uploads/` | Included in server hosting | Embedded in backend container/VM | Single-server disk limits; production needs managed Postgres + S3 `[plan]`. |

---

## 2. Official Pricing & Free-Tier Pages to Check (`NOT VERIFIED`)

Because direct official pricing HTML pages were not fetched in this session, check these exact URLs before quoting unit prices:

| Provider | What It Meters | Status | Official URL to Verify |
| --- | --- | --- | --- |
| **Groq** (`openai/gpt-oss-120b`, `qwen/qwen3.8-27b`) | Input/output tokens per 1M, free-tier RPM/RPD/TPM/TPD | **NOT VERIFIED** | `https://groq.com/pricing/` & `https://console.groq.com/docs/rate-limits` |
| **Google Gemini** (`gemini-flash-latest`, `gemini-flash-lite-latest`) | Input/output tokens per 1M, free-tier RPM/RPD/TPM + privacy terms | **NOT VERIFIED** | `https://ai.google.dev/pricing` & `https://ai.google.dev/gemini-api/docs/rate-limits` |
| **Tavily** (`web_search`) | Credits per search (`basic` vs `advanced`), free monthly credits | **NOT VERIFIED** | `https://tavily.com/#pricing` |
| **Sarvam AI** (`saaras:v3` STT, `bulbul:v4-flash` / `bulbul:v3` TTS) | INR per audio minute (STT), INR per 1,000 chars (TTS), trial credits | **NOT VERIFIED** | `https://www.sarvam.ai/api-pricing` |
| **Open-Meteo** (`weather` & `geocoding`) | Non-commercial free limit vs. commercial API tiers | **NOT VERIFIED** | `https://open-meteo.com/en/pricing` |
| **Cloud Hosting** (CPU VM / GPU worker / Managed Postgres / Redis) | Monthly server + bandwidth + storage costs | **NOT VERIFIED** | Check your target host (e.g., AWS Mumbai `ap-south-1`, GCP Mumbai `asia-south1`, Railway, Render, or E2E Networks GPU pricing). |

---

## 3. Cost-Reduction Levers: Built Today vs. Planned `[plan]`

### Already Built in Code (`[code]`)
1. **`live_feed.json` <1 ms cache (`background_sync.py`):** Hourly weather hubs (12) and mandi pairs (14), plus 6 daily `.gov.in`/ICAR/PIB advisories and up to 100 learned Tavily queries avoid repeated Tavily and Open-Meteo/Agmarknet calls `[code: backend/app/tools/background_sync.py:16-43,618-721]`.
2. **SQLite `tool_cache` (`finale_tools.py`):** Caches `get_weather` (`30 min`), `web_search` (`1 h`), `get_mandi_prices` (`3 h`), and `read_page` (`6 h`) `[code: backend/app/tools/finale_tools.py:75-106]`.
3. **Disk `tts_cache` (`tts.py`):** Hashes `(text, lang, voice_tag)` to `.mp3`/`.wav` on disk (`247` files already cached) so repeated greetings, clarification prompts, and popular answers cost zero Sarvam/gTTS calls `[code: backend/app/speech/tts.py:248-268]`.
4. **Local CPU STT (`stt.py`):** Runs `Indic Conformer 600M` locally first for `mr`/`hi`/`kn`/`ta`/`te`/`ml`, avoiding cloud STT charges on normal turns `[code: backend/app/speech/stt.py:143-152]`.
5. **Output & History Caps (`prompts.py`, `providers.py`, `advisor.py`):** `max_tokens=1500` on Groq, `reasoning_effort="low"`, `history[-6:]` window, `headline <= 220` / `explanation <= 480` in normal mode, and client-side photo downscaling (`<= 1024 px`) keep token counts tight `[code: backend/app/llm/providers.py:85-88]` `[code: backend/app/llm/advisor.py:320]` `[code: frontend/src/utils/imageResize.js:1]`.
6. **Per-User Rate Limits (`ask.py`, `speech.py`):** Caps abuse at `25` asks, `30` STT, and `40` TTS requests per 60s `[code: backend/app/api/ask.py:260]` `[code: backend/app/api/speech.py:21,42]`.

### Planned Cost-Reduction Levers (`[plan]`)
- **Semantic FAQ response cache (`[plan]`):** Cache validated LLM `Answer` objects by `(intent, crop, state, normalized_question)` so common seasonal questions bypass LLM calls completely.
- **Tiered LLM routing (`[plan]`):** Route simple classification/FAQ turns to cheaper small/flash-lite models (`gemini-flash-lite-latest` or self-hosted quantized weights) and reserve `120B` / vision models for complex multi-tool or photo queries.
- **Per-tenant daily/monthly quota & token budgets (`[plan]`):** Enforce hard daily ask/photo caps in Redis before external API bills spike.
- **Batch pre-synthesis (`[plan]`):** Pre-generate common seasonal advisories on Sarvam/GPU Parler once per week into shared S3 audio cache.

---

## 4. How Can a Farmer Afford This? (`[plan]` Business & Adoption Models)

**Core principle:** Small and marginal farmers should **not** pay per question or enter a credit card. Per-query billing creates immediate drop-off and excludes the farmers who need help most.

Below are realistic institutional payer models **`[plan]`** (no partnerships or pilots exist yet):

| `[plan]` Payer Model | Who Pays | Why They Pay | What Would Be Needed to Ship It |
| --- | --- | --- | --- |
| **1. State Agriculture Dept / KVK Deployment** `[plan]` | State government / ICAR-KVK budget | Extends KVK extension officers' reach across thousands of villages in local languages with standardized advisories. | KVK agronomist content sign-off, Indian-region cloud hosting, zero-data-retention DPA, and regional language audits. |
| **2. FPO & Cooperative Subscription** `[plan]` | Farmer Producer Organizations / dairy & agri co-ops | Helps member farmers reduce crop loss, time sprays around rain, and track mandi vs. MSP rates—bundled into existing FPO membership. | FPO admin dashboard, bulk member onboarding, and local mandi/crop customization. |
| **3. Agri-Banks & Crop Insurers (PMFBY)** `[plan]` | Rural banks / crop insurance providers | Timely weather/disease guidance and reminders reduce crop default/claim losses. | Verified audit trail, strict disclaimer/compliance review, and API integration for loan/insurance reminders. |
| **4. Ad-Free CSR / Agri-Input Sponsor Model** `[plan]` | CSR foundations or vetted agri-input sponsors | Funds free farmer access in exchange for transparent institutional attribution (never biased chemical recommendations inside answers). | Strict separation between sponsored funding and neutral KVK-approved agronomic advice (`Rule f` preserved). |
| **5. Free Tier with Caps + Caching** `[plan]` | Platform grant / freemium institutional upgrade | Lets individual farmers try Kisan Mitra free (e.g., capped daily photo/LLM turns, unlimited cached `live_feed.json` weather/MSP/offline answers). | Per-user daily quota in Redis + semantic FAQ cache to keep free-tier marginal cost near zero. |
