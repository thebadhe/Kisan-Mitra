# Kisan Mitra · किसान मित्र

Kisan Mitra helps small and marginal farmers ask practical questions about their crops by voice or text in Marathi, Hindi and English. It is a Scaler × Flow Round 2 prototype designed for farmers who may prefer speaking to typing. Marathi is selected on first visit.

The app covers tomato, onion, soybean, cotton and sugarcane, with guidance on leaf symptoms, pests, irrigation, soil testing, fertilizer and routine crop care. It remembers the current crop while the farmer answers a follow-up. Both modes can look up Indian weather, find official agricultural and scheme pages, and check reported mandi prices when credentials are configured.

## Run with Docker

These commands use Docker Desktop with the Linux container engine and Docker Compose v2. In the clone command, replace `YOUR_REPOSITORY_URL` with the GitHub repository URL. Use the existing project directory if you already have a checkout.

```sh
git clone YOUR_REPOSITORY_URL kisan-mitra
cd kisan-mitra
docker compose up --build
```

Open **http://localhost:3000** when the services are healthy. Default mode requires no secrets, `.env` file or model downloads. Initial image builds need access to the image and dependency registries. Default mode uses browser speech recognition and multilingual keyword matching. Playback uses gTTS in both modes and tries a matching browser voice if online playback fails. The application starts and typed crop questions work without the TTS service.

## Live data and search

| Feature | Provider | Configuration and fallback |
| --- | --- | --- |
| Weather | Open-Meteo Forecast and Geocoding | Key-free for non-commercial use. Ask for a village or district in India. If several places match, choose the corresponding number. The confirmed place is held in the chat session. The reply lists current conditions, three forecast days, the India time zone and the retrieval time. On failure it links to IMD. [Forecast API](https://open-meteo.com/en/docs) · [Geocoding API](https://open-meteo.com/en/docs/geocoding-api) |
| Government schemes and agricultural sources | DDGS search and allowlisted official pages | Key-free and optional. The app checks reachable official pages and links to the evidence. If it cannot verify pages, it labels the limits and returns official reference links. [myScheme](https://www.myscheme.gov.in/) · [ICAR](https://icar.gov.in/) |
| Reported mandi prices | AGMARKNET data via data.gov.in | Set `DATA_GOV_IN_API_KEY` in the environment, or in the ignored root `.env` when using Docker Compose. The app compares the returned commodity and market against the request and displays the reported date, unit, minimum, maximum and modal price. Older reports are labeled. With no key, no matching record or a provider failure, the app links to AGMARKNET. [Official mandi data catalog](https://www.data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi) |
| Crop advice | Local knowledge and optional MiniLM/Qwen | Available without internet once optional models are cached. The live tools are separate from speech recognition and synthesis. |
| General factual questions | Wikipedia in Marathi, Hindi and English | Looks up a reference for supported question patterns such as “प्रकाशसंश्लेषण म्हणजे काय?” and shows a cited excerpt when there is a likely match. Needs internet and respects `KISAN_WEB_SEARCH`. [MediaWiki Search API](https://www.mediawiki.org/wiki/API:Search) |

Set `KISAN_LIVE_TOOLS=0` for offline-only lookups or `KISAN_WEB_SEARCH=0` to disable DDGS and encyclopedia lookup while keeping direct weather, market and official reference checks. Recreate the containers after changing an environment value. Weather lookups are cached for 10 minutes, successful prices and verified searches for up to 15 minutes, and locations for one hour. The app shows a cache hit separately from the provider's observation or report date.

Try **आज पुण्यात पाऊस पडेल का?**, **कल नाशिक में बारिश होगी क्या?**, or **आज लासलगाव बाजारात कांद्याचा भाव किती आहे?**. You can also ask **शेतकऱ्यांसाठी कोणत्या सरकारी योजना उपलब्ध आहेत?**. For crop guidance, **माझ्या टोमॅटोच्या पानांवर पिवळे डाग पडत आहेत.** stays on the local pathway.

## Run with local AI

Use Docker Desktop with the Linux container engine on x86-64. The override replaces the backend image in the same Compose project.

```sh
docker compose -f docker-compose.yml -f docker-compose.ai.yml up --build
```

Open **http://localhost:3000** and look for **Local AI mode**. The mode bar shows Indic Conformer for Marathi and Hindi or Faster Whisper for English alongside multilingual MiniLM, grounded Qwen and Google speech. The first use of each local model can download weights. Pre-cache the model files and compute the knowledge index before a demo:

```sh
docker compose -f docker-compose.yml -f docker-compose.ai.yml build backend
docker compose -f docker-compose.yml -f docker-compose.ai.yml run --rm --no-deps backend python -m app.ai.prepare all
docker compose -f docker-compose.yml -f docker-compose.ai.yml up
```

The named `model_cache` volume persists between starts. Once it is populated, set `KISAN_MODELS_OFFLINE=1` to require cached models. This setting covers local model downloads. Reserve at least 1.2 GiB for files in the model cache and additional disk for Docker images. To cache only selected providers, run the preparation command with `indic-mr`, `indic-hi`, `whisper`, `index` or `qwen` in place of `all`. Starting the default stack again restores Default mode.

On an older or slower CPU, set `KISAN_WHISPER=tiny` before preparing the cache and starting the AI stack to switch the English provider to Tiny. Other options include `KISAN_AI_THREADS` (2), `KISAN_AI_TIMEOUT` (240 seconds), `KISAN_LLAMA_TIMEOUT` (60 seconds), `KISAN_LLM_CONTEXT` (1,536 tokens) and `KISAN_MINILM_FILE`. An AVX2-class x86-64 CPU is the target for the default MiniLM ONNX file. See [.env.example](.env.example) for configuration.

### Model files and hardware

| Provider | Pinned artifact | Approximate download | License |
| --- | --- | ---: | --- |
| AI4Bharat Indic Conformer | Marathi and Hindi INT8 CTC ONNX exports with shared tokens | 188.4 MiB per language | MIT upstream, Apache-2.0 community distribution metadata. [Pinned assets](https://huggingface.co/parismitaglobalsolutions/indicconformer-sherpa-onnx/tree/9721eb71eea141fae0982cfcdb9dd2e3d4953c4a) |
| Faster Whisper Base | Systran multilingual CTranslate2 model and tokenizer | 141.0 MiB | MIT. [Model card](https://huggingface.co/Systran/faster-whisper-base/tree/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66) |
| Faster Whisper Tiny | Optional multilingual substitute for Base | 74.6 MiB | MIT. [Model card](https://huggingface.co/Systran/faster-whisper-tiny/tree/d90ca5fe260221311c53c58e660288d3deb8d356) |
| Multilingual MiniLM L12 v2 | `paraphrase-multilingual-MiniLM-L12-v2` · `onnx/model_quint8_avx2.onnx` and tokenizer | 121.6 MiB | Apache-2.0. [Model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42) |
| Qwen2.5-0.5B-Instruct | Qwen GGUF · `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 468.6 MiB | Apache-2.0. [Model card](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) |
| llama.cpp CPU runtime | Build `b12774` | Included in the optional Docker image build | MIT. [Release](https://github.com/ggml-org/llama.cpp/releases/tag/b12774) |

Local AI assets total approximately 1,108 MiB with both Indic models and Whisper Base, plus Docker images and a small embedding cache. Local AI uses CPU inference and works without a GPU. The audited machine was an Intel Core i3-1115G4 with 16 GiB of physical RAM and 7.61 GiB available to Docker's Linux VM. Performance with 8 GiB of physical RAM remains untested. [Hardware and timing results](docs/verification.md)

## Local development on Windows

Use Python 3.12, or a compatible Python 3.11 installation with wheels for the optional model packages, and Node.js 24.

Run the backend from the repository root. For local configuration, copy `.env.example` to `.env` if that file does not already exist. Process environment variables take precedence. Leave provider keys blank for credential-free startup.

At startup the backend applies pending numbered SQL files from `backend/app/migrations` in a transaction and records the applied version in SQLite. Existing account databases are upgraded in place. Native development uses `.kisan-data/accounts.sqlite3` by default. Compose stores the database in the `farmer_data` volume. Check native readiness at `http://127.0.0.1:8000/api/health` or use `http://localhost:3000/api/health` through the frontend.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

If Python 3.12 is on your PATH without the Windows launcher, use `python -m venv .venv` in the first line. The other commands use the environment directly and work without a PowerShell activation script.

In a second terminal:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

Open **http://localhost:3000**. Vite proxies relative `/api` calls to the local backend. The repository includes working production Dockerfiles and an Nginx reverse proxy with the backend kept on the internal network.

For native Windows local AI, install the optional requirements and extract the CPU llama.cpp archive under `.models\runtime\b12774`. The expected ZIP SHA-256 is `44b70b20f3374eec3d16a002beceefef33cc3565678caeb3eea5f6cacba61836`. [Official llama.cpp Windows CPU archive](https://github.com/ggml-org/llama.cpp/releases/download/b12774/llama-b12774-bin-win-cpu-x64.zip)

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-ai.txt
$env:KISAN_MODE = 'ai'
$env:KISAN_MODEL_CACHE = Join-Path (Get-Location) '.models'
$env:HF_HOME = $env:KISAN_MODEL_CACHE
$env:HF_HUB_DISABLE_XET = '1'
$env:KISAN_LLAMA_SERVER = Join-Path $env:KISAN_MODEL_CACHE 'runtime\b12774\llama-server.exe'
$env:OPENBLAS_NUM_THREADS = '1'
$env:TOKENIZERS_PARALLELISM = 'false'
.\.venv\Scripts\python.exe -m backend.app.ai.prepare all
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

## Voice demo

1. Open the app on localhost or HTTPS in a current browser, start with Marathi, and tap **स्वागत ऐका**.
2. Tap the large microphone and grant permission. Say **माझ्या टोमॅटोच्या पानांवर पिवळे डाग पडत आहेत. काय करू?** In Local AI mode, tap again to finish recording. Review every Marathi transcript, correct it if needed, and press **पाठवा**. The browser mode also asks you to review when speech recognition reports low or unavailable confidence.
3. The app asks whether the spots are on older or newer leaves. Tap the microphone and say **जुन्या पानांवर आहेत.** The answer should retain tomato and suggest checks without naming a disease.
4. Try repeat and stop audio. Clear the conversation and send just the second question. Verify the app asks for more context. Try the Hindi and English variants in the [demo script](docs/demo-script.md).

### Browser compatibility and troubleshooting

- Start with Chrome on desktop or Android for Default mode. Browser recognition support varies and may send speech to a browser-provider service. If it fails, allow microphone access, check the connection, or type the question. [Web Speech API browser documentation](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition)
- Local AI uses MediaRecorder and sends only the short recording to this app. Use HTTPS when opening the app on a phone via a LAN address. Plain HTTP on a LAN IP generally cannot access the microphone. Desktop localhost is a secure-context exception.
- Both modes use gTTS for Marathi, Hindi and English. Tap **Hear the greeting** to start playback. gTTS sends the displayed reply text to Google Translate's speech service. Its availability depends on connectivity and the upstream service. Local AI recordings stay with the app. If gTTS fails, the app tries a matching browser voice and keeps the answer readable. [gTTS documentation](https://gtts.readthedocs.io/en/latest/)
- To use browser voices directly, set `KISAN_TTS_PROVIDER=browser`. Available voices depend on the device and browser. The audited Windows Chrome and Edge profiles exposed English voices only. [Speech synthesis voices](https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis/getVoices)
- If the mode bar cannot connect, check `/api/health` or `docker compose logs backend frontend`. If a model fails to load, run the pre-cache command and check the disk, connection, CPU compatibility and selected cache.
- If port 3000 is busy, stop the process using it before starting Docker or Vite. If port 8000 is busy in local development, change the backend port and set `BACKEND_TARGET` accordingly in `frontend/.env.local`.
- Check `docker version` before retrying a Docker Desktop storage error. Check free space on the drive hosting Docker's data disk. Docker Desktop can move its disk image through **Settings → Resources → Advanced**. [Docker Desktop WSL storage guide](https://docs.docker.com/desktop/features/wsl/)

## Architecture and safety

React, Tailwind and Lucide provide the interface. Nginx routes API traffic to one FastAPI worker. A deterministic conversation engine processes safety, context and clarification in both modes. Local AI decodes to 16 kHz mono and scales PCM samples to floating point. The selected language determines which model runs. Marathi and Hindi use their Indic Conformer CTC exports through sherpa-onnx. Both routes require transcript review before sending. English uses Faster Whisper INT8 with explicit English decoding, VAD, beam size 1 and language-confidence diagnostics. Regional accents, background noise and Marathi–English code-switching can still require corrections.

MiniLM uses 384-dimensional mean-pooled embeddings and NumPy cosine similarity. Qwen2.5-0.5B-Instruct Q4_K_M uses llama.cpp, the GGUF chat template, zero GPU layers and a 128-token output cap. It chooses and orders short passages from up to three relevant documents. The backend validates the selections, includes available sources and asks for more details when evidence is insufficient. Answers from rules and Qwen are labeled by provider.

Local AI also uses the same Qwen model for short general replies. The UI labels these as general Qwen answers. Stable factual questions can use the cited encyclopedia lookup in either mode. Live weather, temperatures and mandi prices come from their dedicated tools. For unsupported current facts, such as a live cricket score, the app reports that it could not verify the information. General Qwen replies can still be inaccurate, especially in Marathi and Hindi.

The knowledge set contains demonstration guidance that requires review by a local agricultural expert. It covers field observations and when to ask a Krishi Vigyan Kendra for help. The app avoids definitive diagnoses, pesticide dosages, chemical mixtures and invented prices or forecasts. In AI mode, an insufficient match produces a request for more information. Audio is decoded in memory and discarded after transcription. Recent structured conversation context is held in memory for up to 30 minutes of inactivity and can be cleared at any time.

See the [three-minute demo and physical device checks](docs/demo-script.md), [verification checklist](docs/verification.md), [architecture and model sources](docs/architecture.md), [limitations](docs/limitations.md) and [pitch and proposed pilot](docs/pitch-deck-content.md).

## API

Swagger UI is at **http://localhost:3000/api/docs**.

| Method and path | Behavior |
| --- | --- |
| `GET /api/health` | Local knowledge and SQLite readability. Returns HTTP 503 if either is unavailable. |
| `GET /api/languages` | Marathi, Hindi and English codes and locales |
| `GET /api/capabilities` | Operating mode, configured providers, timeout and availability settings |
| `GET /api/tools` | Read-only catalog of enabled tool names, sources, input/output schemas and timeout limits |
| `POST /api/chat` | JSON `session_id`, `language` and `message`. Returns intent, crop, answer, clarification state, sources and `response_provider`. External results add `external_data` with the tool, cache status, retrieval time, data date and validated details. |
| `POST /api/session/reset` | JSON `session_id`. Clears temporary session state. |
| `POST /api/transcribe?language=mr` | AI mode only. Send raw audio bytes with an audio Content-Type, up to 8 MiB and 28 seconds. Returns the transcript, decoding language, duration, provider and confirmation flag. Detection and confidence diagnostics are available for the Whisper route. |
| `POST /api/tts` | Available when gTTS is enabled. Send JSON with `text` and `language` (`mr`, `hi` or `en`). Returns `audio/mpeg` or a structured service error. |

```sh
curl -X POST http://localhost:3000/api/chat -H 'Content-Type: application/json' \
  -d '{"session_id":"demo-1","language":"en","message":"My tomato leaves have yellow spots."}'
curl -X POST 'http://localhost:3000/api/transcribe?language=mr' -H 'Content-Type: audio/wav' \
  --data-binary @question.wav
```

Use `curl.exe` on Windows PowerShell. Transcription accepts WebM, Ogg, MP4/M4A, WAV, AAC and MP3 audio. A model error returns a localized message in the UI. The backend returns a stable `detail.code` for AI errors. Common statuses include 409 for Default mode uploads, 413 for size or duration, 415 for unsupported media types, 422 for invalid input, 429 for a busy worker, 503 for unavailable models and 504 for timeouts.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests
npm.cmd --prefix frontend run build
docker compose config --quiet
docker compose -f docker-compose.yml -f docker-compose.ai.yml config --quiet
```

The optional evaluator runs 15 Marathi, Hindi and mixed-language retrieval cases with the real MiniLM model and exercises the Marathi Qwen follow-up. Supply a short local recording for a memory and latency run with all three providers:

```powershell
.\.venv\Scripts\python.exe -m backend.app.ai.evaluate --audio path\to\question.wav --audio-language mr
```

The evaluator needs the native AI setup and development dependencies above. See [verification results](docs/verification.md).

## Roadmap and pilot

Priorities are a field review of the knowledge set, Marathi usability testing on target handsets, and measured recognition performance in rural conditions. A proposed Maharashtra pilot starts with 10–20 farmers, then expands to about 500 across several villages in collaboration with local experts, farmer groups and Krishi Vigyan Kendras. The three-month goal is 70% regular use and reported usefulness. Track recognition success, question resolution, farmer satisfaction and expert-reviewed response accuracy.
