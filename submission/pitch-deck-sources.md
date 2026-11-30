# Kisan Mitra pitch deck sources

Prepared 30 November 2026 for Scaler × Flow Hackathon, Round 2.

## Market figures on slide 4

| Figure | Definition and scope | Official source and publication date |
| --- | --- | --- |
| 146.45 million | All operational agricultural holdings in India in the 2015–16 census. Used as a national scope proxy. | [Ministry of Agriculture & Farmers Welfare, All India Report on Agriculture Census 2015–16](https://hortharyana.gov.in/images/docs/statisticalData/AgriCensus2015-16.pdf), January 2020, Highlights and §4.1.6. |
| 86.08% | Share of Indian operational holdings below two hectares, combining the small and marginal classes in 2015–16. | [All India Report on Agriculture Census 2015–16](https://hortharyana.gov.in/images/docs/statisticalData/AgriCensus2015-16.pdf), January 2020, §4.1.9. |
| 17.11 million | Approximately 171.11 lakh operational holdings in Maharashtra, converted to millions and rounded. The statewide count from Agriculture Census 2021–22 is provisional. Used as an initial market scope proxy. | [Government of Maharashtra, Economic Survey of Maharashtra 2025–26 Highlights](https://plan.maharashtra.gov.in/en/publication/economic-survey-of-maharashtra-2025-26-highlights/), 5 March 2026, Agriculture on page 4 of the [PDF](https://cdnbbsr.s3waas.gov.in/s323af4b45f1e166141a790d1a3126e77a/uploads/2026/03/202603131321750637.pdf). |
| 82.1% | Share of rural Indian households that possessed at least one smartphone in January–March 2025. This is an all-India rural household indicator. | [MoSPI / National Statistics Office, Comprehensive Modular Survey: Telecom, 2025](https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=2132330), 29 May 2025, summary table. |
| Approximately 500 farmers | Proposed reachable pilot across several villages. The first two planning milestones are 10–20 and approximately 100 people. | Project plan in the supplied pitch brief and the [repository’s proposed pilot](../docs/pitch-deck-content.md). |

An operational holding is land managed as one agricultural operating unit. The national and Maharashtra figures use different census years and neither series measures language, addressability, or purchasing intent. The rural access figure counts households. Pilot targets count participating people. The [Ministry’s 21 July 2026 status update](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2287251&lang=1&reg=3) confirmed that fieldwork had been completed for the 2021–22 national census. The update did not give a new all-India holdings total.

## Technical claims and verification

- Application modes, model identifiers and operating requirements. [README](../README.md) · [Architecture](../docs/architecture.md) · [Default Compose](../docker-compose.yml) · [Local AI Compose](../docker-compose.ai.yml)
- Indic Conformer and Faster Whisper routing, MiniLM embeddings, and validated Qwen passage selection. [AI runtime](../backend/app/ai/runtime.py) · [Indic Conformer](../backend/app/ai/indic_conformer.py) · [Faster Whisper](../backend/app/ai/whisper.py) · [Embeddings](../backend/app/ai/embeddings.py) · [Qwen and llama.cpp](../backend/app/ai/llm.py)
- Transcript review, voice playback, session context and prototype safeguards. [App UI](../frontend/src/App.jsx) · [Speech and playback](../frontend/src/hooks/useSpeech.js) · [Conversation engine](../backend/app/conversation.py) · [Safety rules](../backend/app/safety.py) · [Limitations](../docs/limitations.md)
- Hybrid live tool routing, source validation and gTTS. [Live router](../backend/app/tools/router.py) · [Tool registry](../backend/app/tools/providers.py) · [Weather provider](../backend/app/tools/weather.py) · [Market provider](../backend/app/tools/market_prices.py) · [TTS provider](../backend/app/services/tts.py)
- Slide 6 uses the **Current submission verification** section dated 30 November 2026. It records 51 passing backend tests, two successful Docker Compose builds, 3,881 application code lines, 70 tracked files and a 1.175 GiB backend-container memory snapshot. The audited development machine used an Intel Core i3-1115G4 and 16 GiB installed RAM. Inference ran on CPU. The 70-file count describes the verified application snapshot before the presentation deliverables. [Current verification](../docs/verification.md)

## Recognition benchmark

| Dataset | Earlier Faster Whisper Base | Current Indic Conformer |
| --- | ---: | ---: |
| Six human Marathi FLEURS clips | 113.7% WER | 13.7% WER |
| Five synthetic farming clips, including a Marathi–English sample | 98.0% WER | 82.0% WER |

Word error rate (WER) is the sum of substitutions, deletions and insertions divided by the number of reference words. Insertions can raise WER above 100%. Lower is better. Relative reduction on the six human clips was `(113.7 − 13.7) / 113.7 = 87.95%`, rounded to 88%. The Faster Whisper values are the earlier forced-Marathi, beam-3 baseline in the repository. The Indic Conformer values are from the current Docker audit. These are small prerecorded sets. The synthetic results and browser transcript edits show why farm vocabulary and code-switching still need work. [Repository benchmark](../docs/verification.md) · [Google FLEURS dataset](https://huggingface.co/datasets/google/fleurs)

## Provider references

- [AI4Bharat Indic Conformer community ONNX export](https://huggingface.co/parismitaglobalsolutions/indicconformer-sherpa-onnx/tree/9721eb71eea141fae0982cfcdb9dd2e3d4953c4a) · [Faster Whisper Base](https://huggingface.co/Systran/faster-whisper-base) · [Multilingual MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) · [Qwen GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) · [llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b12774)
- [gTTS documentation](https://gtts.readthedocs.io/en/latest/) · [Open-Meteo forecast API](https://open-meteo.com/en/docs) · [Open-Meteo commercial terms and pricing](https://open-meteo.com/en/pricing) · [India Meteorological Department](https://mausam.imd.gov.in/)
- [DDGS project](https://github.com/deedy5/ddgs) · [myScheme](https://www.myscheme.gov.in/) · [ICAR](https://icar.gov.in/) · [AGMARKNET mandi-price catalog](https://www.data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi) · [MediaWiki Search API](https://www.mediawiki.org/wiki/API:Search)

## Screenshot provenance and open checks

- Slides 1, 3 and 6 use Chrome captures of the actual Local AI build at port 3000 on 30 November 2026. The two Marathi conversation turns were typed into the running app. The second carried forward the tomato context and returned Qwen-selected guidance. The Delhi weather capture came from a live Open-Meteo lookup at approximately 14:08 IST. The deck crops screenshots to fit and reproduces all essential claims as selectable text. Slide 2 uses the [project’s farm artwork](../frontend/public/maharashtra-fields.jpg).
- Local AI speech tests used prerecorded samples. Human pronunciation and physical microphone testing on the presentation device remain open. Default-mode Chrome and Edge returned `no-speech` for the prerecorded Marathi test. Keyed live mandi retrieval and review by a local agricultural expert are also pending. [Manual device checks](../docs/demo-script.md#physical-microphone-and-marathi-pronunciation)
- The 70% regular-use goal and the separate 70% helpfulness goal are proposed three-month pilot objectives. Partner outreach and farmer enrollment are planned. The reviewed repository supplied the project identity and had no confirmed team name.
