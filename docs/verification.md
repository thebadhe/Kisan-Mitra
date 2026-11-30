# Verification

## Current submission verification · 30 November 2026

Docker Desktop initially reported an I/O error writing BuildKit's `containerd-overlayfs/metadata_v2.db`. The Windows runner also reported a full disk during that earlier build. At the start of this audit, C: had 1.68 GiB free and contained the 22.76 GiB Docker data VHDX. D: had 44.58 GiB free. The Desktop processes were present, but the Docker WSL distribution was stopped and the CLI could not reach the engine.

Terminating the stopped Docker WSL distribution and restarting the installed Desktop processes restored Docker Engine 29.8.1. Both model cache volumes were present afterward. The engine reported 11.91 GB of BuildKit cache, including 2.805 GB of private cache. The recovery used a restart and retained the disk and volumes.

The Default Compose build ran from a clean export of the staged source as `docker compose up -d --build --wait`. Both containers became healthy in 43.79 s and the frontend served Kisan Mitra on port 3000. The export had no `.env`, the backend had zero volume mounts, and the market API key was absent. A separate run of the same image with `--network none` started successfully and answered a typed crop question.

The Local AI backend rebuilt in 113.38 s. The full Compose override with `up -d --build --wait` then used those built layers and became healthy in 10.44 s. It reused the existing `hackthon_model_cache` volume. With `KISAN_MODELS_OFFLINE=1`, `app.ai.prepare all` located both Indic Conformer models, Whisper, the 64 × 384 MiniLM index and the Qwen weights in 0.4 s. The same built frontend served both modes on port 3000. C: had 0.22 GiB free immediately after the Local AI startup check.

The Default container returned dated weather from Open-Meteo, verified PM-KISAN and Agriculture Ministry myScheme links, and returned the official AGMARKNET link when credentials were absent. Tomato follow-ups kept the crop in Marathi, Hindi and English. All three replies produced decodable gTTS MP3s. Chrome and Edge played the Marathi greeting, automatic reply and replay. Stop triggered a pause in both.

Chrome and Edge both returned `no-speech` for the prerecorded Marathi clip through Default-mode Web Speech recognition. The same app instance accepted typed Marathi questions. In a controlled browser test, an injected gTTS HTTP 503 produced the localized text fallback and invoked the instrumented matching English browser voice. The page made zero TTS requests before playback.

In Local AI, the Marathi, Hindi and English two-turn tomato checks each kept the crop and returned cited passages selected by Qwen. The follow-up requests took 18.15 s, 6.51 s and 3.37 s respectively. Marathi was the first retrieval and generation request after startup. All three replies produced decodable gTTS audio. The Delhi weather lookup took 1.11 s and the official scheme lookup took 0.32 s. The mandi request received the AGMARKNET link and an unavailable status with no key configured.

The rebuilt Local AI container transcribed six human FLEURS clips at 13.7% word error rate and five synthetic farming clips at 82.0%. The first human clip took 5.82 s including decoder initialization, and the remaining human clips took 0.67–3.03 s. A 4.54 s Hindi clip synthesized by gTTS returned a coherent tomato sentence with confirmation required. Faster Whisper Base returned a usable transcript for an 11 s English speech recording. These measurements cover prerecorded input. The synthetic farming clips still needed corrections. [FLEURS dataset](https://huggingface.co/datasets/google/fleurs)

In Local AI mode, Chrome and Edge played the Marathi greeting, automatic reply and replay, and paused on Stop. After running the three recognizers and the grounded answer paths, the Local AI backend container used 1.175 GiB and the frontend used 6.305 MiB in the Docker snapshot.

Chrome captured two prerecorded Marathi farming fixtures through MediaRecorder and sent them to the rebuilt backend. Both editable transcripts appeared before the app sent either question. After correction, the first answer asked about the affected leaves and the follow-up retained tomato and used grounded Qwen. The measured times from stopping capture to displaying the replies were 2.33 s and 2.82 s, including automated transcript edits.

### Current submission readiness checklist

| Requirement | Status | Evidence |
| --- | --- | --- |
| Docker Desktop health and preserved model storage | PASS | The restarted engine answered `docker info` and `docker buildx du`. Both named model caches remained available. |
| Default Compose rebuild and port 3000 | PASS | Clean Git source export built and served the Kisan Mitra title and healthy API on port 3000. |
| Local AI Compose rebuild and port 3000 | PASS | The rebuilt image started with the preserved cache. All pinned models and the MiniLM index were located offline. |
| Default startup without credentials, `.env` or model downloads | PASS | There was no `.env`, backend volume mount or market key. The image ran crop chat with networking disabled. |
| Marathi, Hindi and English chat, memory and local AI model labels | PASS | Both modes retained tomato context in all three languages. Local AI returned grounded Qwen passages and exercised real Indic Conformer, Whisper, MiniLM and llama.cpp. |
| Default-mode Marathi browser STT on the audited browser profiles | FAIL | Chrome and Edge returned `no-speech` for prerecorded Marathi. Typed questions worked. |
| Local AI prerecorded STT and transcript confirmation | PASS | Indic Conformer returned Marathi and Hindi transcripts with confirmation required. Faster Whisper returned English text. The two Chrome recording turns required transcript edits and retained tomato context. |
| Default and Local AI gTTS with playback controls | PASS | Decodable Marathi, Hindi and English MP3s in both modes. Chrome and Edge played the Marathi greeting, automatic reply and replay, and paused on Stop. The simulated gTTS failure exercised both fallback branches. |
| Live weather, official scheme links and no-key mandi fallback | PASS | Both modes returned live weather and verified scheme links. Missing credentials produced the official AGMARKNET link without a price. |
| Credential-backed mandi price retrieval | NOT TESTED | The audit ran without a data.gov.in key. Validated price records are covered by fixture tests. |
| Backend, frontend and dependency checks | PASS | 51 backend tests passed. Vite production build, `npm ls`, production `npm audit` and `pip check` passed. Both Docker images also passed `pip check`. |
| Repository source and exclusions | PASS | The Git index exported 70 source, asset, lock and documentation paths. The excluded-path and credential-signature checks did not report a match. |
| Application source size | PASS | 3,881 lines across the Python application and frontend JS and JSX files, excluding tests and generated output. |
| Setup, three-minute demo, physical device instructions and pitch | PASS | [README](../README.md) · [Demo and manual checks](demo-script.md) · [Pitch deck content](pitch-deck-content.md) |
| Physical microphone and human Marathi pronunciation | NOT TESTED | Audibility, pronunciation and recognition on the presentation hardware require the [manual checks](demo-script.md#physical-microphone-and-marathi-pronunciation). |
| Performance with 8 GiB of physically installed RAM | NOT TESTED | The host has 16 GiB installed. Docker reported 7.61 GiB of VM memory. |
| Local agricultural expert review | NOT TESTED | Crop guidance remains demonstration content. |
| External publication and organizer submission | NOT TESTED | Local verification only. |

## Historical live temperature and general questions · 30 November 2026

Chrome on port 3011 exercised the exact mixed-language queries from the reported issue. Open-Meteo returned fresh data for “Pune che aaj che weather kase aahe” in 1.23 s and “Delhi che temperature” in 1.19 s. Repeating the Delhi query took 0.14 s and showed the cached reading with the original retrieval timestamp. The weather cache lasts up to 10 minutes and distinguishes Delhi in the National Capital Territory from same-name places.

The browser returned a localized greeting for “नमस्ते” and a clickable Marathi reference for “प्रकाशसंश्लेषण म्हणजे काय?” in 0.66 s. The native API also retrieved Hindi and English references for questions about rainbows and lunar phases. A generated welcome message for a farming workshop used the real Qwen2.5-0.5B-Instruct Q4_K_M model through llama.cpp and displayed the general-answer label in 2.89 s. A live cricket-score question reported that the information could not be verified. Market quotes still require a configured data.gov.in key.

All 51 backend tests passed and the Vite production build passed. The browser run used native Local AI behind the application on port 3011.

## Historical native speech provider and backend layout update · 30 November 2026

At the time of this audit, Local AI used the pinned AI4Bharat Indic Conformer CTC exports for Marathi and Hindi and Faster Whisper Base INT8 for English. Default mode used browser recognition and playback. Local AI used gTTS. The API reported the recognition provider per language and required confirmation for every Indic Conformer transcript.

| Marathi fixture group | Earlier Faster Whisper Base, forced Marathi and beam 3 | Indic Conformer |
| --- | ---: | ---: |
| Six human FLEURS recordings, word error rate | 113.7% | 13.7% |
| Five synthetic farming recordings, word error rate | 98.0% | 82.0% |

Indic Conformer character error rates were 3.3% on the human recordings and 62.9% on the synthetic farming recordings. Both providers were scored against the same references. Indic Conformer still missed important words in the short farming fixtures and the Marathi–English clip. No farming prompt or transcript substitutions were used. The fixture set covers a small range of speakers and conditions. [Google FLEURS](https://huggingface.co/datasets/google/fleurs) · [Pinned Indic Conformer exports](https://huggingface.co/parismitaglobalsolutions/indicconformer-sherpa-onnx/tree/9721eb71eea141fae0982cfcdb9dd2e3d4953c4a)

On native Windows, loading the cached Marathi recognizer took 3.56 s in a direct process probe. The first Marathi API request took 7.08 s including model and runtime initialization. The five subsequent human clips took 0.48–2.10 s. A 4.54 s synthesized Hindi farming sentence took 1.10 s on first use and 0.46 s on repeat. An 11 s English JFK recording took 4.38 s on first use and 2.20 s on repeat. The Hindi result is a software-path check with synthesized speech.

The real gTTS endpoint returned decodable MP3s for Marathi, Hindi and English. Three short requests took 0.80 s, 0.37 s and 0.28 s respectively. The revised Python suite passed 44 tests, the Vite production build passed, and both Compose configurations validated. The project `.venv` passed `pip check`. The historical comparison and hardware audits below identify their previous providers explicitly.

Chrome and Edge emitted playback events for the Marathi greeting, automatic answer and replay. Stop paused playback in both browsers. Chrome also recorded two synthetic farming clips through MediaRecorder. The UI held both transcripts for editing, and the microphone tracks ended before submission. After correction, the first reply used the knowledge rules and the follow-up used MiniLM retrieval and Qwen passage selection. The warmed turns took 0.67 s and 1.79 s from stopping capture to the displayed reply, including automated edits. Marathi pronunciation and physical microphone quality still require a human check.

The native live-tool regression returned fresh Open-Meteo results for Pune in 1.23 s and Nashik in 1.16 s. It verified official myScheme links in 0.41 s and returned the AGMARKNET link without a price in 0.01 s because the market key was absent. Ambiguous and missing locations prompted clarification. A warmed Qwen follow-up completed in 1.04 s. [Open-Meteo](https://open-meteo.com/) · [myScheme](https://www.myscheme.gov.in/) · [AGMARKNET data](https://www.data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi)

The native backend used 901.1 MiB RSS and its llama.cpp process used 523.9 MiB RSS after running the speech and grounded-answer paths. At that snapshot Windows reported 15.71 GiB of usable RAM and 1.95 GiB available. The Docker rebuild in that audit hit a storage write error while committing the BuildKit layer. Native verification used port 3011.

## Historical live data and tool audit · 30 November 2026

Both Docker modes served the live-tool build on port 3000. The backend suite passed 40 tests and the Vite production build passed. The new tests cover the tool schemas and allowlist, input validation, cache expiry, ambiguous places, weather failure, missing market credentials, historical price records, unsafe model proposals, prompt-like webpage content and private-network rejection. A mobile-width Chrome test checked the clickable source, date, retrieval time and time zone.

| App request | Genuine result observed | Default | Local AI |
| --- | --- | ---: | ---: |
| आज पुण्यात पाऊस पडेल का? | Open-Meteo returned Pune, Maharashtra and three forecast days. At the source's 11:30 IST observation, current temperature was 27.7°C with 37% humidity and 0 mm precipitation. | 1.58 s | 1.46 s |
| कल नाशिक में बारिश होगी क्या? | Open-Meteo returned Nashik and the 1 December forecast. The response led with the requested date and reported a 0% maximum precipitation probability for that forecast day. | 1.35 s | 1.33 s |
| आज लासलगाव बाजारात कांद्याचा भाव किती आहे? | The app reported unavailable pricing and included the official AGMARKNET catalog. No market key was configured. A separate unauthenticated request to the data.gov.in resource returned HTTP 400. | 0.02 s | 0.02 s |
| शेतकऱ्यांसाठी कोणत्या सरकारी योजना उपलब्ध आहेत? | The app checked myScheme. The AI-mode run verified the PM-KISAN scheme page and the Agriculture Ministry listing and returned their links. | 0.92 s | 0.44 s |
| माझ्या टोमॅटोच्या पानांवर पिवळे डाग पडत आहेत. | The local knowledge pathway asked about leaf age and pests in both modes. In AI mode, the follow-up used the real local Qwen pathway in 14.55 s on first use. | 0.02 s | 0.02 s |
| Repeat weather request using the session location | Cached forecast, with the original retrieval timestamp preserved. | 0.02 s | 0.02 s |

Times are local HTTP round trips through Nginx. They are samples, not latency guarantees. The weather observations and forecast figures are audit snapshots from 30 November 2026 and should be fetched again for a demo. [Open-Meteo Forecast API](https://open-meteo.com/en/docs) · [Official mandi data catalog](https://www.data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi) · [PM-KISAN](https://www.myscheme.gov.in/schemes/pm-kisan)

A live geocoding request for Bori returned several matches, including villages in Madhya Pradesh and Maharashtra. The app asked the user to choose a location before requesting a forecast.

DDGS discovery returned four allowlisted links in a PM-KISAN search. A separate scheme discovery and verification test fetched the PM-KISAN and myScheme HTML pages. Agricultural searches also exercised the reference-link fallback. The TNAU endpoint timed out and the ICAR apex host failed TLS hostname verification on the audit connection. The app preserves TLS verification and labels unchecked links as unavailable live data.

Qwen's structured selection was valid JSON on all six labeled Marathi, Hindi and English examples and picked the expected category on five. It misclassified the Marathi scheme example as agricultural search. The actual chat routed that example to government sources with its deterministic rule. Authenticated market values remain unverified on this machine. Fixtures tested filtering, report dates, decimals, units, and the old-report label.

Default-mode Docker backend memory measured 38.89 MiB idle and 44.70 MiB after the live and browser checks. The earlier idle baseline was 33.13 MiB, a 5.76 MiB difference across these runs. The AI-mode backend started at 39.46 MiB before loading any models. After the live-data checks and recorded-audio regression it used 875.3 MiB, and the frontend used 4.79 MiB. The earlier warmed AI backend snapshot was 855.0 MiB. The 20.3 MiB difference comes from two separate runs. Browser memory is outside the Docker snapshots.

The recorded Marathi regression also passed in Local AI mode. Both transcripts remained editable before submission. In the warmed repeat, the two turns took 2.92 s and 3.77 s from stopping capture to the displayed reply, including automated transcript correction. The current speech-accuracy and on-device speech playback limitations are described in the earlier audit.

## Earlier speech and submission audit · 30 November 2026

The Windows project uses Python 3.12.16. The earlier backend suite ran 29 tests covering the API, multilingual crop follow-ups, irrelevant retrieval after a farm conversation, weather and market fallbacks, agricultural safety, session reset, model failure and audio validation. The Vite production build passed.

## Marathi recognition comparison

Faster Whisper Base INT8 ran on two CPU threads with six human Marathi FLEURS validation clips (5.46–16.98 s), five separately reported eSpeak NG farming fixtures (1.73–16.26 s), and one attenuated copy of a human clip. The synthetic set included tomato and yellow spots, soybean, onion, cotton, sugarcane, soil testing, a short follow-up, and one recording alternating Marathi and English. Ground-truth text from the dataset and fixture scripts was used only for scoring. [Google FLEURS](https://huggingface.co/datasets/google/fleurs) · [eSpeak NG](https://github.com/espeak-ng/espeak-ng/blob/master/docs/languages.md)

| Decoding trial | Human WER | Synthetic WER | Attenuated clip WER | Human median decode |
| --- | ---: | ---: | ---: | ---: |
| Explicit `mr`, beam 1, default VAD (previous) | 198.9% | 226.0% | 123.1% | 1.92 s |
| Explicit `mr`, beam 3, default VAD (selected) | 113.7% | 98.0% | 169.2% | 2.79 s |
| Automatic language, beam 1 | 232.6% | 160.0% | 123.1% | 4.48 s |
| Automatic language, beam 3 | 126.3% | 158.0% | 169.2% | 4.33 s |
| Explicit `mr`, beam 1, VAD disabled | 231.6% | 226.0% | 123.1% | 3.21 s |
| Explicit `mr`, beam 1, more permissive VAD | 217.9% | 226.0% | 115.4% | 2.76 s |
| Explicit `mr`, beam 1, bounded gain | 197.9% | 226.0% | 284.6% | 2.61 s |
| Explicit `mr`, beam 1, Marathi farming prompt | 108.4% | 104.0% | 100.0% | 4.72 s |

WER is corpus word error rate after Unicode normalization and punctuation removal. Script substitutions count as errors, and insertions can push the rate above 100%. These small sets measure this fixture run. The timings are for decoding comparisons, with independent language diagnostics timed separately. The permissive VAD trial used a 0.38 threshold, 500 ms silence and 350 ms padding. The gain trial targeted −23 dBFS with a +12 dB ceiling and peak protection.

- The original 7.32 s FLEURS sample measured −37.8 dBFS. Beam 1 returned garbled transliteration. Beam 3 sometimes returned repeated characters for the same sample, even with a near-zero mean log probability. The production filter discarded that repeated segment in the follow-up test and returned an empty transcript that prompts the farmer to try again.
- On the mixed fixture, automatic detection chose English and returned an empty result. Explicit Marathi with beam 3 retained “yellow spots” and part of “irrigation”, but still misspelled other words. Marathi was detected correctly on four of six human clips and none of the five synthetic fixtures.
- A prompt containing common crop names and farming terms encouraged Devanagari, while the evaluation still produced wrong words and repetitions. The gain variant also introduced or worsened loops on some quiet clips. The shipped settings use explicit Marathi with beam 3, standard VAD, and no initial prompt or extra gain. UI confirmation remains required for every Local AI Marathi turn.
- The backend decoder converts input to 16 kHz mono and scales signed PCM to float. The audio matrix exercised 16 kHz source audio and 22.05 kHz generated recordings. A 48 kHz stereo round trip of a human clip returned the original 87,360 samples with 0.976 waveform correlation against the direct decode. The end-to-end test also exercised browser-encoded Opus.

## Docker and browser checks

- Both Compose files passed configuration validation. A local clone contained all build inputs and none of the generated files. The default images rebuilt without BuildKit build-layer cache. `docker compose up --build` served the real Kisan Mitra title, UI and API on port 3000. The clone had no `.env`, API credentials, or model artifacts, and the default backend had zero mounts. Startup after the build took 21.95 s.
- The optional AI setup downloaded the three pinned artifacts into a new named Docker volume and generated the 64 × 384 index in 121.6 s without credentials. An unauthenticated Hugging Face rate warning did not prevent setup.
- `docker compose -f docker-compose.yml -f docker-compose.ai.yml up --build` served the same clone in Local AI mode in 9.68 s with images already present and the prepared cache attached. Chrome captured two Marathi audio fixtures through MediaRecorder as browser-encoded audio. The live FastAPI endpoint ran Whisper on both. Both transcripts needed correction, the UI held them for review before sending, and both capture tracks closed before chat. After correction, the first turn used the knowledge rules to ask about leaf age. The follow-up used MiniLM embeddings and cosine ranking, then Qwen through llama.cpp selected validated passages with the tomato context and a source. The UI displayed the answers.
- Chrome UI automation verified the Marathi typed conversation and session reset in Default mode, the low-confidence confirmation control, the missing voice notice and a 360 px layout. A separate native Web Speech trial used the recording fixture and real browser recognizers. Chrome and Edge both started with `mr-IN` and began capturing audio. Chrome ended without a result and Edge returned an empty result. Browser recognition is service-dependent, and typing remains available.
- Chrome 158.0.8127.37 and Edge 158.0.4370.45 each exposed three `en-US` system voices and zero Marathi or Hindi voices. The Marathi greeting and answer playback controls displayed the localized missing-voice notice. Marathi pronunciation, audible greeting, automatic answer, replay and cancellation during actual Marathi playback could not be verified on this device. Test a browser/device exposing `mr-IN` before presenting. An optional eSpeak NG Marathi fallback would be CPU-only, offline, and key-free. It was used only to make QA fixtures and still needs a pronunciation check as a product voice. [eSpeak NG supported languages](https://github.com/espeak-ng/espeak-ng/blob/master/docs/languages.md)
- An English control run with a real Chrome system voice emitted speech start events for the greeting, automatic answer and replay. Explicit Stop called cancellation. Starting the AI microphone called cancellation before `getUserMedia`.

## Agricultural knowledge review

All ten entries carry `demo_requires_expert_review`. Three entries have source records and seven are explicitly demonstration guidance without a source. The tomato reference is from Minnesota and provides context for symptom observation. It does not establish local crop treatment. The government soil-testing FAQ link was updated to its reachable PDF path. IMD and AGMARKNET remain official fallback links. The live tools display numeric values only from validated provider records.

The passages contain no diagnostic conclusions, product-specific pesticide dosing or mixing recipes. The rules ask for symptoms and route diagnosis and hazardous treatment requests to an agricultural adviser. An agricultural expert still needs to review the content before field use. [UMN Extension tomato leaf spots](https://extension.umn.edu/garden-and-home/yard-and-garden/gardening-in-minnesota/yard-and-garden-problems/tomato-leaf-spot-diseases) · [Soil Health Card FAQ](https://soilhealth.dac.gov.in/files/FAQ_Final_English.pdf) · [IMD](https://mausam.imd.gov.in/responsive/agromet_adv_ser_district_level_wx_forecast.php) · [AGMARKNET](https://data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi)

## Hardware and Local AI benchmark

Windows reported one 16 GiB physical memory module and 15.71 GiB of usable RAM. Available Windows memory sampled during the review was approximately 2.36–3.04 GiB. The CPU was an Intel Core i3-1115G4, and the only reported GPU was Intel UHD integrated graphics. Docker's Linux VM reported 7.61 GiB and four logical CPUs. The Compose backend has no additional container RAM cap. The earlier 8 GB figure is consistent with the Docker VM allocation. The audit could not establish the origin of that figure or certify performance on an 8 GiB physical host.

| Native Windows measurement with cached model files | Observed result |
| --- | ---: |
| Whisper Base model load | 8.61 s |
| Marathi transcription of the 7.32 s clip with diagnostics, after model load (3 trials) | 13.45 s median (10.20–23.95 s) |
| MiniLM ONNX model load | 2.77 s |
| Load precomputed embedding index | 0.05 s |
| MiniLM encode and cosine search (5 calls) | 22 ms median |
| Qwen GGUF and llama.cpp load | 4.07 s |
| Qwen passage selection, first call after load | 6.19 s |
| Qwen passage selection, subsequent calls (3 trials) | 2.82 s median |
| Grounded follow-up with a warm model | 6.82 s |
| Python provider process after all three models ran | 615.6 MiB RSS |
| llama.cpp child process after inference | 525.7 MiB RSS |

The native benchmark ran during the audit alongside Docker activity. The times are observations on this device with two configured inference threads. The prior 15-query MiniLM evaluation found the expected entry first 13 times and in the top three 15 times. This audit additionally ran five real off-topic queries after a tomato turn. Before the context fix, two received tomato passages. After the fix, all five requested clarification and returned zero references.

| Docker memory snapshot | Backend | llama.cpp | Frontend | Combined containers |
| --- | ---: | ---: | ---: | ---: |
| Default mode at idle, Docker stats | 33.13 MiB | — | 4.70 MiB | 37.83 MiB |
| Local AI after a voice conversation, Docker stats | 855.0 MiB | Included in backend | 4.79 MiB | 859.79 MiB |
| Warm Local AI, Linux process RSS | 699.4 MiB Python | 626.9 MiB | — | — |

The per-process figures include shared mappings. Docker stats uses container-level memory accounting. Measurements exclude the Windows browser.

| Fresh-clone browser turn | Audio uploaded | Stop to transcript | Send to reply | Stop to reply |
| --- | ---: | ---: | ---: | ---: |
| First Marathi tomato question, first load of Whisper | 4.32 s | 3.03 s | 0.07 s | 3.14 s |
| Marathi follow-up, first use of MiniLM and Qwen | 2.16 s | 5.36 s | 16.66 s | 22.05 s |
| First Marathi tomato question, warmed stack | 4.32 s | 2.30 s | 0.10 s | 2.44 s |
| Marathi follow-up, warmed stack | 2.16 s | 1.82 s | 1.29 s | 3.14 s |

Stop-to-reply includes the automated transcript correction and ends at the HTTP answer. A human review and spoken playback would add time.

## Historical submission checklist for the Whisper and browser TTS version

The following results describe the earlier implementation. See the current submission checks at the top of this document.

| Requirement | Status | Evidence |
| --- | --- | --- |
| Git repository with reproducible submission files | PASS | 49 source, lock, asset and documentation files tracked in the local submission branch. A local clone built successfully. |
| Exclude model weights, local environments, secrets and build output | PASS | Git index and clean clone checked. No files matching the checked secret signatures were found. |
| Root Docker Compose with Default-mode `up --build` | PASS | Rebuilt from the clean clone and served the app. |
| Optional Local AI Compose command | PASS | Fresh volume prepared and the real AI browser pipeline ran from the clone. |
| Port 3000 displays the actual app | PASS | Kisan Mitra title, UI, and FastAPI through Nginx exercised in both modes. |
| Default startup with no keys, `.env` or compulsory model downloads | PASS | Fresh checkout, no listed credential environment variables and no model mounts. An optional `.env.example` is tracked. |
| Original application logic of approximately 300 lines or more | PASS | 2,224 lines counted across Python and frontend JS/JSX, excluding tests, generated files and JSON assets. |
| README covers setup, dependencies, safety, demo, testing and limitations | PASS | Model IDs, sizes and licenses, run commands and recovery steps are documented. |
| Marathi, Hindi and English, six farm topics, typed fallback and session context | PASS | API and UI tests cover locale selection, farm turns, clear chat and mobile layout. |
| Required health, language, capability, chat, reset and audio APIs | PASS | 29 automated backend tests plus live port 3000 checks. |
| CPU-only Local AI and transparent model/provider labels | PASS | Real Whisper, MiniLM and llama.cpp ran in one backend worker. Qwen performed constrained passage selection. |
| Low-confidence handling and irrelevant-retrieval clarification | PASS | Marathi transcript review blocked submission before confirmation. Five real off-topic queries after a tomato turn returned clarification. |
| Agricultural safety and honest weather and prices | PASS | Unreviewed demo entries are labeled. Hazardous treatment instructions and invented weather or price figures were absent. |
| Reliable Marathi voice input without extensive correction on the audited device | FAIL | Default native browsers returned no usable text. Local AI required corrections on both farming fixture turns. |
| End-to-end spoken Marathi demo on the audited device | FAIL | Chrome and Edge exposed zero Marathi voices. The fixture workflow reached a displayed answer. |
| Physical microphone and Marathi pronunciation on the actual presentation setup | NOT TESTED | A human device check is still needed. |
| Performance with 8 GiB of installed physical memory | NOT TESTED | The audited Windows host had 16 GiB, with 7.61 GiB assigned to the Docker VM. |
| Local agronomist validation for field use | NOT TESTED | The expert review is still pending. |
| Public repository link or external submission, if required by the organizer | NOT TESTED | This audit used local Git and Docker. |

## Visual asset

The built-in ImageGen tool created [the welcome-panel farm image](../frontend/public/maharashtra-fields.jpg).

> Photorealistic editorial landscape of smallholder farm fields in Maharashtra, India, warm early-morning light, low green hills softly layered on the horizon, a few field trees and green vegetable rows across the foreground, natural olive and forest greens. Wide 3:2 framing for a web welcome-panel background, with the strongest photographic detail on the right. No text, logos, buildings, or people.
