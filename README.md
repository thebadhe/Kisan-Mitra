# Kisan Mitra · किसान मित्र

Kisan Mitra helps small and marginal farmers ask practical questions about their crops by voice or text in Marathi, Hindi and English. It is a Scaler × Flow Round 2 prototype designed for farmers who may prefer speaking to typing. Marathi is selected on first visit.

The app covers tomato, onion, soybean, cotton and sugarcane, with guidance on leaf symptoms, pests, irrigation, soil testing, fertilizer and routine crop care. It remembers the current crop while the farmer answers a follow-up. Weather and mandi cards give links to current official information. The app has no live feeds.

## Run with Docker

From the project root:

```sh
docker compose up --build
```

Open **http://localhost:3000**. There are no required secrets, environment files or model downloads. Initial image builds need internet access for container images and dependencies. The default mode recognizes speech through the browser and uses multilingual keyword matching with local knowledge. Browser text-to-speech reads replies when the device has a matching voice.

## Run with local AI

Use Docker Desktop with the Linux container engine on x86-64. The override replaces the backend image in the same Compose project.

```sh
docker compose -f docker-compose.yml -f docker-compose.ai.yml up --build
```

Open **http://localhost:3000** and look for **Local AI mode** in the mode bar. It shows Faster Whisper, multilingual MiniLM, grounded Qwen and browser speech synthesis. The first request to each provider can download model files and take longer. Pre-cache the three models and compute the knowledge index for a live demo:

```sh
docker compose -f docker-compose.yml -f docker-compose.ai.yml build backend
docker compose -f docker-compose.yml -f docker-compose.ai.yml run --rm --no-deps backend python -m app.ai.prepare all
docker compose -f docker-compose.yml -f docker-compose.ai.yml up
```

The named `model_cache` volume persists between starts. Once it is populated, set `KISAN_MODELS_OFFLINE=1` to require cached models. Reserve about 1 GB of disk for model assets and additional disk for Docker images. Starting the default stack again restores Default mode.

On an older or slower CPU, set `KISAN_WHISPER=tiny` before preparing the cache and starting the AI stack. This selects the multilingual Tiny model. Other options include `KISAN_AI_THREADS` (2), `KISAN_AI_TIMEOUT` (240 seconds), `KISAN_LLAMA_TIMEOUT` (60 seconds), `KISAN_LLM_CONTEXT` (1,536 tokens) and `KISAN_MINILM_FILE`. An AVX2-class x86-64 CPU is the target for the default MiniLM ONNX file. See [.env.example](.env.example) for configuration.

### Model files and hardware

| Provider | Pinned artifact | Approximate download | License |
| --- | --- | ---: | --- |
| Faster Whisper Base | Systran multilingual CTranslate2 model and tokenizer | 141.0 MiB | MIT. [Model card](https://huggingface.co/Systran/faster-whisper-base/tree/ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66) |
| Faster Whisper Tiny | Optional multilingual substitute for Base | 74.6 MiB | MIT. [Model card](https://huggingface.co/Systran/faster-whisper-tiny/tree/d90ca5fe260221311c53c58e660288d3deb8d356) |
| Multilingual MiniLM L12 v2 | `paraphrase-multilingual-MiniLM-L12-v2` · `onnx/model_quint8_avx2.onnx` and tokenizer | 121.6 MiB | Apache-2.0. [Model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42) |
| Qwen2.5-0.5B-Instruct | Qwen GGUF · `qwen2.5-0.5b-instruct-q4_k_m.gguf` | 468.6 MiB | Apache-2.0. [Model card](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) |
| llama.cpp CPU runtime | Build `b12774` | Included in the optional Docker image build | MIT. [Release](https://github.com/ggml-org/llama.cpp/releases/tag/b12774) |

Base-mode AI assets total approximately 731 MiB, plus Docker images and a small embedding cache. Local AI uses CPU inference and works without a GPU. The audited machine was an Intel Core i3-1115G4 with 16 GiB of physical RAM and 7.61 GiB available to Docker's Linux VM. Performance with 8 GiB of physical RAM remains untested. [Hardware and timing results](docs/verification.md)

## Local development on Windows

Use Python 3.12, or a compatible Python 3.11 installation with wheels for the optional model packages, and Node.js 24.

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
- Play the greeting manually if autoplay is blocked. If a matching Marathi, Hindi or English voice is unavailable, the app shows a localized message and keeps the answer readable. Available voices depend on the browser and operating system. [Speech synthesis voices](https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis/getVoices)
- The audited Windows Chrome and Edge profiles exposed English voices only. Use a presentation device that exposes an `mr-IN` voice and check pronunciation on that device before the demo. eSpeak NG has a lightweight, offline Marathi voice that could be evaluated as a future fallback. It is outside the shipped stack. [eSpeak NG supported languages](https://github.com/espeak-ng/espeak-ng/blob/master/docs/languages.md)
- If the mode bar cannot connect, check `/api/health` or `docker compose logs backend frontend`. If a model fails to load, run the pre-cache command and check the disk, connection, CPU compatibility and selected cache.
- If port 3000 is busy, stop the process using it before starting Docker or Vite. If port 8000 is busy in local development, change the backend port and set `BACKEND_TARGET` accordingly in `frontend/.env.local`.

## Architecture and safety

React, Tailwind and Lucide provide the interface. Nginx routes API traffic to one FastAPI worker. A deterministic conversation engine processes safety, context and clarification in both modes. Local AI decodes to 16 kHz mono, then uses Faster Whisper Base on two CPU threads with INT8 and VAD. Marathi uses explicit `mr` decoding and beam size 3. Hindi and English retain beam size 1. Automatic language detection supplies diagnostics. On the small Marathi evaluation set, beam size 3 reduced repetitions, while even confident Marathi transcripts could be inaccurate. The app discards unusually repetitive segments and asks the farmer to review every Local AI Marathi transcript before sending it.

MiniLM uses 384-dimensional mean-pooled embeddings and NumPy cosine similarity. Qwen2.5-0.5B-Instruct Q4_K_M uses llama.cpp, the GGUF chat template, zero GPU layers and a 128-token output cap. It chooses and orders short passages from up to three relevant documents. The backend validates the selections, includes available sources and asks for more details when evidence is insufficient. Answers from rules and Qwen are labeled by provider.

The knowledge set contains demonstration guidance that requires review by a local agricultural expert. It covers field observations and when to ask a Krishi Vigyan Kendra for help. The app avoids definitive diagnoses, pesticide dosages, chemical mixtures and invented prices or forecasts. In AI mode, an insufficient match produces a request for more information. Audio is decoded in memory and discarded after transcription. Recent structured conversation context is held in memory for up to 30 minutes of inactivity and can be cleared at any time.

See [architecture and model sources](docs/architecture.md), [limitations](docs/limitations.md) and [prototype pitch and proposed pilot](docs/pitch-deck-content.md).

## API

Swagger UI is at **http://localhost:3000/api/docs**.

| Method and path | Behavior |
| --- | --- |
| `GET /api/health` | API and local knowledge availability |
| `GET /api/languages` | Marathi, Hindi and English codes and locales |
| `GET /api/capabilities` | Operating mode, configured providers, timeout and available features |
| `POST /api/chat` | JSON `session_id`, `language` and `message`. Returns intent, crop, answer, clarification state, sources and `response_provider`. |
| `POST /api/session/reset` | JSON `session_id`. Clears temporary session state. |
| `POST /api/transcribe?language=mr` | AI mode only. Send raw audio bytes with an audio Content-Type, up to 8 MiB and 28 seconds. Returns transcript, detected and decoding languages, confidence diagnostics, duration, provider and whether confirmation is needed. |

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

Priorities are a field review of the knowledge set, Marathi usability testing on target handsets, and measured recognition performance in rural conditions. Live IMD and mandi data are candidates for later integrations. A proposed Maharashtra pilot starts with 10–20 farmers, then expands to about 500 across several villages in collaboration with local experts, farmer groups and Krishi Vigyan Kendras. The three-month goal is 70% regular use and reported usefulness. Track recognition success, question resolution, farmer satisfaction and expert-reviewed response accuracy.
