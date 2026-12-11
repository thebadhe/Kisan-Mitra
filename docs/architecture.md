# Architecture

```mermaid
flowchart LR
    a[Farmer] --> b[React on port 3000]
    b -->|Default mode| c[Browser speech recognition]
    b -->|Local AI mode| d[MediaRecorder]
    d -->|Short audio upload| e[Indic Conformer for Marathi and Hindi, Whisper for English]
    c --> f[Transcript confirmation]
    e --> f
    b -->|Typed question| g[FastAPI chat]
    f --> g
    g --> h[Safety and session context]
    h -->|Default| i[Keyword knowledge lookup]
    h -->|Local AI and sufficient retrieval| j[MiniLM cosine search and Qwen passage selection]
    h -->|Live-scoped query| m[Validated backend tool registry]
    m --> n[Guarded HTTPX and bounded cache]
    n --> k
    i --> k[Localized reply]
    j --> k
    k --> l[gTTS with browser-voice fallback]
```

## Components

- Nginx serves the frontend and API on the same origin. Vite proxies the API in development. Both modes use gTTS with a browser-voice fallback. The client requests audio only during playback. Starting a recording cancels pending playback and stops audio.
- `ConversationEngine` uses Unicode-normalized keyword matching, crop aliases, known symptoms and pending clarification. Its in-memory store caps sessions and history. `KnowledgeRetriever` allows another implementation of the rule lookup.
- `app/main.py` manages startup and mounts the routers in `app/api`. The API package contains public request and response models and the account, chat, speech and health endpoints.
- `app/auth` holds credential validation, hashing and cookie sessions. `app/db.py` opens SQLite and initializes its existing tables from `app/migrations/001_accounts.sql`.
- `app/offline` holds the keyword matcher, knowledge reader and bundled passages. `app/ai` coordinates CPU inference, embeddings and retrieval. `app/config.py` holds the local model settings and pins.
- `app/speech` holds audio decoding, Indic Conformer, Faster Whisper and gTTS. Models initialize on first use. The process keeps one Indic decoder resident at a time. Whisper and MiniLM stay resident after use.
- `app/llm` contains the local Qwen generator and optional online advisor, its prompt and output schemas. Qwen runs in a loopback-only llama.cpp subprocess and stays warm until shutdown or a generation timeout.
- `app/tools` holds the router, registry, shared schemas and HTTP transport. It has separate modules for geocoding, weather, market prices, web search, government schemes and local knowledge search.
- `app/scripts` contains the model preparation and evaluation commands. Both commands also accept their original `app.ai` module paths.
- A single slot covers uploads and local inference. The slot stays occupied while native work is still running after an HTTP timeout. Qwen requests have their own time limit. Failed generation leaves conversation context available for retry.
- The corpus expands each entry into one document per language. Embeddings cover brief examples and document text. Guidance is split into sentence passages. The versioned NumPy cache stores normalized vectors and document metadata and rebuilds when the corpus or model changes.
- The generation route checks cosine relevance, honors explicit crop and topic information, and restricts passages to the appropriate entry when the rule engine identifies one. Qwen receives short local passages and generates evidence indexes. The application validates the indexes before rendering guidance.
- The live router handles weather, market prices and scheme queries deterministically. It remembers a confirmed place for the session and refuses to resolve an ambiguous name without a selection. Unanswered agriculture questions can reach official search. In AI mode, a warmed Qwen process may propose one structured request for an approved search or local lookup. The backend validates the entire request and uses deterministic routing if the proposal is unsuitable. Weather and market figures are rendered directly from validated fields.
- The tools declare input and output schemas, timeouts and data sources. The registry caps concurrent requests, coalesces identical work and discards expired entries. Weather uses at most one geocoding call and one forecast call. Agricultural search checks up to three official pages. The reference lookup reads a short encyclopedia excerpt in the selected language for eligible general questions. Its text is displayed with attribution and stays outside the model prompt.
- Local AI uses the same Qwen checkpoint for short general replies and labels them separately from selected agricultural passages. Requests for unsupported live facts receive a verification message. Field decisions continue through the agricultural evidence and clarification paths.
- HTTPX uses HTTPS and DNS-pinned public addresses with TLS hostname validation. The backend validates each redirect against the source allowlist, limits response sizes and keeps the market key on the fixed API endpoint. DDGS builds and parses the DuckDuckGo request through the same guarded transport. Page text is used for verification. It never enters a Qwen prompt, and webpage instructions cannot initiate requests or alter tools.

## Public model and knowledge references

- Faster Whisper Base model conversion, MIT. [Systran model card](https://huggingface.co/Systran/faster-whisper-base)
- AI4Bharat Indic Conformer INT8 CTC models for Marathi and Hindi, distributed as community ONNX exports. [Pinned model card](https://huggingface.co/parismitaglobalsolutions/indicconformer-sherpa-onnx/tree/9721eb71eea141fae0982cfcdb9dd2e3d4953c4a)
- Paraphrase Multilingual MiniLM L12 v2 and its public ONNX release, Apache 2.0. [Sentence Transformers model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)
- Official Qwen2.5-0.5B-Instruct GGUF, Apache 2.0. [Qwen Q4_K_M file](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/main/qwen2.5-0.5b-instruct-q4_k_m.gguf)
- llama.cpp CPU runtime, MIT. [Pinned runtime release](https://github.com/ggml-org/llama.cpp/releases/tag/b12774)
- Tomato symptom reference from an agricultural extension service in the US. Local applicability of the demo advice still requires expert review. [University of Minnesota Extension](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/yard-and-garden-problems/tomato-leaf-spot-diseases)
- Official soil-testing, forecast and mandi references. [Soil Health Card FAQ](https://soilhealth.dac.gov.in/files/FAQ_Final_English.pdf) · [IMD district forecasts](https://mausam.imd.gov.in/responsive/agromet_adv_ser_district_level_wx_forecast.php) · [AGMARKNET daily mandi data](https://data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi)
