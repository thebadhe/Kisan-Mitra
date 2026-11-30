# Verification

Audited on 30 November 2026. The Windows project uses Python 3.12.16. The backend suite ran 29 tests covering the API, multilingual crop follow-ups, irrelevant retrieval after a farm conversation, weather and market fallbacks, agricultural safety, session reset, model failure and audio validation. The Vite production build passed.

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

All ten entries carry `demo_requires_expert_review`. Three entries have source records and seven are explicitly demonstration guidance without a source. The tomato reference is from Minnesota and provides context for symptom observation. It does not establish local crop treatment. The government soil-testing FAQ link was updated to its reachable PDF path. IMD district forecasts and the AGMARKNET catalog are outbound links. The app never obtains or repeats number values as live prices or forecasts.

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

## Submission readiness

This checklist follows the supplied hackathon and technical briefs.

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
| Agricultural safety and honest weather and prices | PASS | Unreviewed demo entries are labeled. No live values or hazardous treatment instructions were produced. |
| Reliable Marathi voice input without extensive correction on the audited device | FAIL | Default native browsers returned no usable text. Local AI required corrections on both farming fixture turns. |
| End-to-end spoken Marathi demo on the audited device | FAIL | Chrome and Edge exposed zero Marathi voices. The fixture workflow reached a displayed answer. |
| Physical microphone and Marathi pronunciation on the actual presentation setup | NOT TESTED | A human device check is still needed. |
| Performance with 8 GiB of installed physical memory | NOT TESTED | The audited Windows host had 16 GiB, with 7.61 GiB assigned to the Docker VM. |
| Local agronomist validation for field use | NOT TESTED | The expert review is still pending. |
| Public repository link or external submission, if required by the organizer | NOT TESTED | This audit used local Git and Docker. |

## Visual asset

The built-in ImageGen tool created [the welcome-panel farm image](../frontend/public/maharashtra-fields.jpg).

> Photorealistic editorial landscape of smallholder farm fields in Maharashtra, India, warm early-morning light, low green hills softly layered on the horizon, a few field trees and green vegetable rows across the foreground, natural olive and forest greens. Wide 3:2 framing for a web welcome-panel background, with the strongest photographic detail on the right. No text, logos, buildings, or people.
