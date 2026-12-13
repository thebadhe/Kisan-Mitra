# 06 · Production Scaling, Reliability & Security

> **Rule:** Section 1–4 describe the **exact current codebase** (verified in [12-evidence-log.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/12-evidence-log.md)). Section 5 onward describes the **`[plan]`** for production scale—not built yet.

---

## 1. What Happens If Many Users Hit the Server Simultaneously Today?

### Current Architecture Bottlenecks (From Code)

| Layer | Current Implementation (`[code]`) | What Happens Under High Concurrency Today |
| --- | --- | --- |
| **Worker processes** | `uvicorn ... --workers 1` (`backend/Dockerfile:12`). | One Python process handles all traffic; cannot use multiple processes without breaking `_BUCKETS` rate limiter and `live_feed.json` file-write assumptions. |
| **Async vs. blocking calls** | `/api/ask` & `/api/ask/stream` are `async def` calling `run_in_threadpool` for SQLite `[code: backend/app/api/ask.py:420-491]`; `stt.py`, `tts.py` (Parler), and `read_page` (`trafilatura`/`pypdf`) use `asyncio.to_thread` `[code: backend/app/speech/stt.py:152-154]` `[code: backend/app/tools/finale_tools.py:369,376]`; sync routes (`accounts.py`, `workspace.py` except `/dashboard`) run on FastAPI's AnyIO threadpool. | Network I/O (Groq, Gemini, Tavily, Open-Meteo, Sarvam) runs concurrently on the event loop, while CPU/disk work competes for the Python threadpool and CPU cores. |
| **SQLite concurrency** | WAL mode (`PRAGMA journal_mode=WAL`), `timeout=5s`, `foreign_keys=ON` `[code: backend/app/db.py:54,73-74]`. | WAL permits concurrent readers, **but only one writer at a time**. Heavy concurrent registrations (`scrypt` + insert), message inserts, and `tool_cache` writes serialize and can raise `sqlite3.OperationalError: database is locked` past `5s`. |
| **Rate limiter** | In-memory `defaultdict(deque)` (`_BUCKETS`) in `rate_limit.py:6-23`: `25/60s` ask, `30/60s` STT, `40/60s` TTS per user ID. | Per-process only (lost on restart; not shared if `workers > 1`). Also never evicts idle keys from `_BUCKETS` over long uptimes. |
| **Speech model & STT** | Single `_conformer` (`Indic Conformer 600M`) and `whisper.model` loaded lazily under `threading.Lock()` `[code: backend/app/speech/stt.py:51-64]`. | First cold call blocks thread while loading model weights (`warmup()` attempts preloading Conformer at startup `[code: backend/app/main.py:99]`). Concurrent voice uploads queue on CPU cores (`threads=2` for Whisper `[code: backend/app/config.py:69]`). |
| **TTS queue & slots** | `TTSService` allows only 1 active `_parler_task` at a time (skipped on `cpu`), `gTTS` uses `asyncio.Semaphore(2)`, disk cache reads/writes are local `[code: backend/app/speech/tts.py:96,264-274]`. | Cached audio (`247` files) is fast; uncached `gTTS` is capped at 2 concurrent Google RPC requests per process (`6s` per chunk, `18s` total). |
| **External HTTP & APIs** | `PublicHTTP` uses `asyncio.Semaphore(6)` `[code: backend/app/tools/public_http.py:54]`. Groq, Gemini, Tavily, Sarvam, and `data.gov.in` enforce their own per-key RPM/TPM/daily quotas. | Under crowd load, free-tier API keys will hit HTTP `429`, triggering Groq -> Gemini -> `_offline_answer`. |
| **Timeouts & deadlines** | `LLMClient` (`12s` Groq, `15s` Gemini); `Advisor.run` (`28s` loop, `10s` tool, `15s` repair); `FinaleTools` (`8s` HTTP, `3.5s` Agmarknet, `5s` `read_page`); `Sarvam` (`15s`); `gTTS` (`6s`/`18s`); Nginx `proxy_read_timeout 600s` `[code: frontend/nginx.conf:19]`. | Prevents hung sockets, though worst-case sequential fallback (Groq `12s` + Gemini `15s` + offline) approaches the `28s` loop cap. |

### Measured Server Micro-Benchmarks (Mocked LLM & Tools)
> **Strict label:** **Mocked LLM (`advisor.run` mocked), measures ONLY our FastAPI + SQLite + rate-limiter overhead**—not real Groq/Gemini/STT/TTS/network latency.

1. **Sequential 30-request rate-limit verification (`POST /api/ask`):**
   - **Command:** `.\.venv\Scripts\python.exe -c "... TestClient POST /api/ask x 30 ..."`
   - **Result:** `seq_30: 1.409 s`, `codes: {200: 25, 429: 5}` — confirms 25 requests succeed and requests 26–30 are rejected cleanly with `HTTP 429` `[ran: 2026-12-12]`.
2. **Concurrent 20-request check (`POST /api/ask`, 20 ms simulated async LLM sleep):**
   - **Command:** `.\.venv\Scripts\python.exe -c "... asyncio.gather(20 x httpx.AsyncClient POST /api/ask) ..."`
   - **Result:** `conc_20: 0.961 s`, `codes: {200: 20}` — confirms all 20 concurrent requests completed without SQLite lock errors or crashes `[ran: 2026-12-12]`.

---

## 2. Reliability & Failure Modes (Existing Code)

- **Cloud LLM failure tracking:** `app.state.llm_failures` increments on `LLMProviderError`/`TimeoutError`/`HTTPError` in `ask.py:414` and resets to `0` on success (`ask.py:410`). When `llm_failures >= 2`, `GET /api/health` reports `components.llm.status = "degraded"` `[code: backend/app/api/health.py:33-35]`.
- **SSE fallback:** If `/api/ask/stream` drops before emitting `event: answer`, `App.jsx:388-391` automatically retries via `POST /api/ask`.
- **Audio & TTS resilience:** `useLiveVoice.js:458-463` pauses hands-free listening after 2 consecutive STT errors (`MAX_CONSECUTIVE_STT_ERRORS=2`) or `429 rate_limit`; `speakSegments` prefetches segment `i+1` and falls back to `window.speechSynthesis` if `/api/tts` returns `503` `[code: frontend/src/hooks/useLiveVoice.js:571-610]`.
- **Live feed atomic writes:** `BackgroundFeedSync._atomic_write` writes `.json.tmp` then atomically replaces `.kisan-data/live_feed.json` so crashes don't corrupt the offline feed `[code: backend/app/tools/background_sync.py:267-274]`.

---

## 3. Security, Privacy & Consent

### What Is Built Today (`[code]`)
- **Password hashing & brute-force lock:** `scrypt` (`n=2^16, r=8, p=2`) + 16-byte random salt; `login_attempts` blocks after `8` failed tries in `15` minutes (`HTTP 429`) `[code: backend/app/auth/security.py:3-13]` `[code: backend/app/db.py:95-110]`.
- **Session cookies:** `kisan_session` (`HttpOnly`, `SameSite=Strict`, `path=/api`, `Secure` on HTTPS or `KISAN_SECURE_COOKIE=1`), opaque 32-byte token stored SHA-256 hashed in SQLite (`30`-day TTL) `[code: backend/app/auth/accounts.py:6-33]`.
- **Upload isolation & validation:**
  - Images capped at `4 MB`, verified by JPEG/PNG/WebP magic bytes, stored under random UUID filenames, and served via `/api/uploads/{filename}` only after regex check (`^[0-9a-f]{32}\.(jpg|png|webp)$`), DB ownership check (`owns_uploaded_image`), and resolved-path parent check `[code: backend/app/api/ask.py:277-294]` `[code: backend/app/api/workspace.py:98-115]`.
  - Audio capped at `8 MiB` and `28s` (`audio.py:42-55`, `config.py:61-62`).
- **SSRF guard:** `read_page` & `PublicHTTP` allow only `http`/`https`, resolve DNS via `public_ip`, reject private/loopback/reserved/multicast IPs, limit redirects to 4, cap response size (`1 MB` / `160 KB`), and test `127.0.0.1`, `localhost`, `169.254.169.254`, and `file://` `[code: backend/app/tools/public_http.py:24-85]` `[test: test_ssrf_read_page_blocks_private_and_local]`.
- **CORS:** Restricted via `ALLOWED_ORIGINS` (default `http://localhost:3000`) `[code: backend/app/config.py:44]` `[code: backend/app/main.py:126-132]`.

### Privacy & Consent Gaps (`[NOT VERIFIED]` / `[plan]`)
- **Third-party data flow:** Text questions, farm profile (`village`, `district`, `state`, `crops`, `land_acres`), and resized leaf photos go to Groq (and Gemini fallback); search queries go to Tavily; audio goes to Sarvam on Conformer failure; TTS text goes to Sarvam / Google Translate (`gTTS`).
- **Consent & retention:** No explicit regional-language consent modal, data-export/delete-account endpoint, or automatic upload photo TTL purge exists yet `[plan]`.

---

## 4. Production Scaling & Reliability Plan (`[plan]` — FUTURE, NOT BUILT)

| Area | `[plan]` Production Target | Why It Solves Current Bottleneck |
| --- | --- | --- |
| **Stateless API Tier** `[plan]` | Multiple Uvicorn/Gunicorn FastAPI replicas behind Nginx/cloud ALB with zero local disk state. | Removes single-process bottleneck; enables zero-downtime rolling deploys. |
| **PostgreSQL** `[plan]` | Managed Postgres replacing SQLite (`accounts`, `conversations`, `messages`, `reminders`) with connection pooling (`pgbouncer`). | Eliminates SQLite single-writer lock under concurrent users. |
| **Redis** `[plan]` | Shared Redis for distributed sliding-window rate limiting, `tool_cache`, and `live_feed` snapshots. | Keeps rate limits and caches consistent across all API replicas. |
| **Object Storage** `[plan]` | S3 / Cloudflare R2 for plant photos (with 30-day lifecycle purge) and shared TTS audio cache. | Removes `.kisan-data/uploads/` and `.models/tts_cache/` from ephemeral container disks. |
| **Dedicated GPU Speech Workers** `[plan]` | Task queue (Redis Streams / Celery) feeding GPU worker pods running Indic Conformer 600M & Indic Parler-TTS (`device="cuda"`). | Unblocks FastAPI event loop/CPU threads and enables sub-second local neural TTS (`tts.py:270` already supports non-CPU `tts_device`). |
| **Timeouts & Circuit Breakers** `[plan]` | Keep existing per-tool/LLM timeouts; upgrade `app.state.llm_failures` counter into a proper Redis-backed circuit breaker (open/half-open states) + per-IP & per-tenant token budgets (cost guards). | Avoids hammering degraded upstream APIs and prevents runaway monthly API bills. |
| **Observability & Backups** `[plan]` | Structured JSON logs with correlation IDs, Prometheus metrics (latency histograms, STT/TTS fallback rates, 429/5xx counts), Sentry error alerts, and automated daily Postgres snapshots. | Gives operators visibility into real-world Marathi/South Indian failures. |
| **Deployment & Load Testing** `[plan]` | Update `Dockerfile`/`docker-compose.yml` for Finale env vars, run HTTPS TLS termination, and execute `k6` or `Locust` load tests (separate mocked-LLM saturation runs + throttled live-API soak tests) against staging before any FPO/KVK rollout. | Verifies target p95 latency and DB pool limits before real farmers onboard. |
