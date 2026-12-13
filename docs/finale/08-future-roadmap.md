# 08 · Future Roadmap (`[plan]` — Proposals, Not Built)

> **Important:** Everything in this document is **`[plan]`** (proposed future work). Nothing listed here is built or verified today. Each item traces directly to a gap found in our code and test audit ([12-evidence-log.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/12-evidence-log.md)).

---

## Priority 1: Immediate Cleanup & Measurement (`[plan]` — Week 1 Post-Finale)

1. **Clean up legacy Round 2 code and stale tests `[plan]`:**
   - Remove or migrate broken `/api/chat` (`chat.py:40` calls non-existent `advisor.answer`), `/api/transcribe` (`local_ai = None`), and `backend/tests/test_speech.py` (`ModuleNotFoundError: backend.app.ai`).
   - Update `test_api.py`, `test_live_tools.py`, and `test_startup.py` for `/api/health` `"components"`, `user_version == 2`, and `.env` isolation, and add `pytest`/`httpx2` test execution in CI.
   - Fix small bugs spotted in audit: `SARVAM_V4_VOICES` missing `ml` and `ta` female mapped to `kavitha_te_conversation` (`tts.py:41-48`), and `frontend/index.html:10` omitting Malayalam.
   - Update `Dockerfile` and `docker-compose.yml` for Finale env vars (removing obsolete `KISAN_MODE=ai`, `KISAN_MINILM_FILE`, and `llama-server`).
2. **Build a measured evaluation suite `[plan]`:**
   - Create a repeatable benchmark of real farmer audio + text + leaf photos across all 7 languages (`mr`, `hi`, `en`, `kn`, `ta`, `te`, `ml`), recording STT WER, tool selection accuracy, script correctness, safety compliance, and end-to-end latency.
3. **Native-speaker & noisy-field voice testing `[plan]`:**
   - Have native speakers rate Kannada, Tamil, Telugu, and Malayalam STT/TTS and answer phrasing.
   - Tune `useLiveVoice.js` VAD thresholds (`MIN_LEVEL`, `FLOOR_MULTIPLIER`, `SPEECH_END_SILENCE_MS`) in outdoor/mandi ambient noise.

---

## Priority 2: Agronomic Validation & Farmer Usability (`[plan]` — Pilot Readiness)

4. **KVK / Agricultural University review `[plan]`:**
   - Have Maharashtra KVK / agricultural experts review `entries.json` (currently tagged `demo_requires_expert_review`), `NON_PLANT_PHOTO_COPY`, and `WeatherSummaryCard` spray thresholds (`precipitation > 0.2`, `todayRain >= 50%`, `humidity >= 80%`, `hi >= 36°C`).
   - Add structured **KVK / Agriculture Officer escalation** workflows (district KVK directory lookup + shareable summary).
5. **Expand regional crop, scheme & MSP maintenance `[plan]`:**
   - Move `CROP_REGISTRY` MSPs (`msp_reference.py`) from hardcoded Python into a dated, versioned data feed updated after each CCEA announcement, and expand state-specific crop/scheme coverage beyond Maharashtra (`kn`, `ta`, `te`, `ml` offline rules too—currently `_offline_answer` drops them to English).
6. **Consent, privacy & UX trial with 10–20 farmers `[plan]`:**
   - Add a clear spoken + on-screen regional-language privacy/consent notice explaining what goes to third-party APIs, plus account deletion and photo auto-purge.
   - Observe 10–20 real farmers using the app on budget Android phones over 3G/4G without developer help.

---

## Priority 3: Access Channels & Offline-First Depth (`[plan]` — Reaching All Farmers)

7. **WhatsApp & Toll-Free IVR Phone-Call Channels `[plan]`:**
   - **WhatsApp Business channel `[plan]`:** Expose `Advisor.run` + `FinaleTools` + `analyze_photo` behind a WhatsApp webhook so farmers can send voice notes and leaf photos inside an app they already use.
   - **Toll-Free IVR Voice Gateway `[plan]`:** Connect telephony (SIP/Exotel/Twilio) to `/api/stt` and `/api/tts` so farmers with basic feature phones (no smartphone/internet) can ask questions over a voice call.
8. **SMS OTP & Proactive Push / SMS Alerts `[plan]`:**
   - Complete Indian DLT registration and add SMS OTP login/password-reset (`backend/app/auth/`).
   - Deliver due farming reminders (`reminders` table) and severe weather/rain spray warnings via Web Push or SMS instead of only showing them when the app opens.
9. **True Offline-First Mode with Local TTS `[plan]`:**
   - Enable GPU/quantized local `Indic Parler-TTS` (`tts_device != "cpu"` already scaffolded in `tts.py:270`) on edge/kiosk servers or lightweight on-device TTS + local Service Worker PWA caching so uncached replies also speak offline.

---

## Priority 4: Production Infrastructure & Governance (`[plan]` — Scale)

10. **Multi-worker stateless backend (`[plan]`):**
    - Replace SQLite with PostgreSQL, `_BUCKETS` / `tool_cache` / `live_feed.json` with Redis, local `.kisan-data/uploads/` with S3/R2, and offload Indic Conformer + Parler-TTS onto autoscaled GPU workers.
    - Add Prometheus/OpenTelemetry metrics, Redis circuit breakers, cost-cap guards, and staged `k6`/Locust load testing before partnering with FPOs, cooperatives, or state agriculture departments.
