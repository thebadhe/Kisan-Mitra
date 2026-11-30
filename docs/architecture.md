# Architecture

```mermaid
flowchart LR
    a[Farmer] --> b[React on port 3000]
    b -->|Default mode| c[Browser speech recognition]
    b -->|Local AI mode| d[MediaRecorder]
    d -->|Short audio upload| e[FastAPI and Faster Whisper]
    c --> f[Transcript confirmation]
    e --> f
    b -->|Typed question| g[FastAPI chat]
    f --> g
    g --> h[Safety and session context]
    h -->|Default| i[Keyword knowledge lookup]
    h -->|Local AI and sufficient retrieval| j[MiniLM cosine search and Qwen passage selection]
    i --> k[Localized reply]
    j --> k
    k --> l[Browser speech synthesis]
```

## Components

- Frontend serves from Nginx using the same origin for application and API. Vite proxies the API in development. Browser speech synthesis selects a voice in the requested language and pauses when a new recording starts.
- `ConversationEngine` uses Unicode-normalized keyword matching, crop aliases, known symptoms and pending clarification. Its in-memory store caps sessions and history. `KnowledgeRetriever` allows another implementation of the rule lookup.
- `Transcriber`, `Embedder`, `Retriever` and `Generator` are provider interfaces. The optional models are initialized on first use. Faster Whisper and ONNX stay resident after use. Qwen runs in a single loopback-only llama.cpp subprocess and stays warm until the API shuts down or a generation timeout forces a restart.
- A single slot covers uploads and local inference. The slot stays occupied while native work is still running after an HTTP timeout. Qwen requests have their own time limit. Failed generation leaves conversation context available for retry.
- The corpus expands each entry into one document per language. Embeddings cover brief examples and document text. Guidance is split into sentence passages. The versioned NumPy cache stores normalized vectors and document metadata and rebuilds when the corpus or model changes.
- The generation route checks cosine relevance, honors explicit crop and topic information, and restricts passages to the appropriate entry when the rule engine identifies one. Qwen receives short correlated passages and generates a JSON array of evidence indexes. The application validates the indexes before rendering the localized passages and references. Clarifications, safety responses and live-data directions come from deterministic logic.

## Public model and knowledge references

- Faster Whisper Base model conversion, MIT. [Systran model card](https://huggingface.co/Systran/faster-whisper-base)
- Paraphrase Multilingual MiniLM L12 v2 and its public ONNX release, Apache 2.0. [Sentence Transformers model card](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)
- Official Qwen2.5-0.5B-Instruct GGUF, Apache 2.0. [Qwen Q4_K_M file](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/blob/main/qwen2.5-0.5b-instruct-q4_k_m.gguf)
- llama.cpp CPU runtime, MIT. [Pinned runtime release](https://github.com/ggml-org/llama.cpp/releases/tag/b12774)
- Tomato symptom reference from an agricultural extension service in the US. Local applicability of the demo advice still requires expert review. [University of Minnesota Extension](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/yard-and-garden-problems/tomato-leaf-spot-diseases)
- Official soil-testing, forecast and mandi references. [Soil Health Card FAQ](https://soilhealth.dac.gov.in/files/FAQ_Final_English.pdf) · [IMD district forecasts](https://mausam.imd.gov.in/responsive/agromet_adv_ser_district_level_wx_forecast.php) · [AGMARKNET daily mandi data](https://data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi)
