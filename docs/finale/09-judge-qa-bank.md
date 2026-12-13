# 09 · Judge Q&A Bank (65 Questions)

> **How to practice:** Read the **15 starred (`★`) hardest questions** first—those are the sharpest technical, safety, business, and honesty traps. Every answer is written to be spoken in **20–40 seconds**.
>
> **Status tags:** `[VERIFIED]` (backed by code + tests/runs in [12-evidence-log.md](file:///d:/Projects/Hackthon/Kisan-Mitra/docs/finale/12-evidence-log.md)), `[PARTLY VERIFIED]` (code exists, live E2E/scale not run here), `[NOT VERIFIED]` (missing benchmark, external pricing, or field study).

---

## Group 1: Problem & Impact

### Q1. Who is your target user and why not just build a web portal? `[PARTLY VERIFIED]`
- **Answer:** Our target user is an Indian smallholder farmer using a smartphone in the field who finds typing in regional scripts slow or difficult. Instead of navigating separate websites for weather, mandi rates, schemes, and disease guides, Kisan Mitra puts one microphone button and camera button on a single screen and reads answers aloud in short, plain sentences.
- **Evidence:** `[code: frontend/src/components/HomeScreen.jsx:42-104]` `[code: backend/app/llm/prompts.py:23-24]` `[NOT VERIFIED: farmer user study]`
- **Do not say:** "Farmers cannot read at all" or quote rural smartphone percentages from memory without checking the MoSPI citation.
- **Likely follow-up:** How do you help a farmer who cannot read the buttons at all?

### Q2. ★ How do you handle illiterate or semi-literate users? `[PARTLY VERIFIED]`
- **Answer:** Once a family member or field worker helps sign in—or the farmer taps "Continue as Guest"—the interface centers on a large microphone button, a labeled "Hear the greeting" button, and auto-read spoken answers with segment-by-segment highlighting. However, initial sign-in, switching settings, and reading source links still require basic reading or assistance, and we have not run a real user study with non-literate farmers yet.
- **Evidence:** `[code: frontend/src/components/HomeScreen.jsx:48-75]` `[code: frontend/src/App.jsx:279-302,339-366]` `[NOT VERIFIED: farmer usability study]`
- **Do not say:** "Zero literacy is required from start to finish."
- **Likely follow-up:** Why not use an ordinary phone call (IVR) instead of a web app?

### Q3. Why focus on Maharashtra first instead of all of India? `[VERIFIED]`
- **Answer:** Weather via Open-Meteo and web search work across India, and our `INDIAN_STATES` selector covers all states and union territories. However, our offline fallback entries and demo guest profile (Niphad, Nashik) are centered on Maharashtra crops like tomato, onion, soybean, cotton, and sugarcane, and state-level agronomic nuances require local expert review before claiming pan-India crop depth.
- **Evidence:** `[code: backend/app/db.py:115-119]` `[code: backend/app/india_states.py:3-42]` `[code: backend/app/offline/knowledge/entries.json]`
- **Do not say:** "We have verified agronomic coverage for every Indian district."
- **Likely follow-up:** How would you expand to another state like Punjab or Karnataka?

### Q4. What makes Kisan Mitra useful in the field right when a farmer sees a problem? `[VERIFIED]`
- **Answer:** A farmer can attach a photo of a diseased leaf directly alongside a spoken question, and the home screen immediately surfaces a deterministic field-spray advisory—for example warning them not to spray pesticides if today's rain probability is 50% or higher or precipitation exceeds 0.2 mm.
- **Evidence:** `[code: frontend/src/components/WeatherSummaryCard.jsx:88-105]` `[code: frontend/src/App.jsx:145-148]`
- **Do not say:** "The weather spray alert replaces an agronomist's field visit."
- **Likely follow-up:** Where does that spray threshold come from?

---

## Group 2: Voice & Languages

### Q5. ★ Which languages did you actually test? `[PARTLY VERIFIED]`
- **Answer:** In code, the voice picker supports 7 languages—Marathi, Hindi, English, Kannada, Tamil, Telugu, and Malayalam—and the UI screen supports Marathi, Hindi, and English. Automated backend tests verified Marathi, Hindi, and English offline rules, and the Finale redesign tests verified English `/api/ask` plus Kannada fallback-to-English in offline mode. Live end-to-end voice recognition and native-speaker quality for Kannada, Tamil, Telugu, and Malayalam are NOT VERIFIED yet.
- **Evidence:** `[code: frontend/src/components/HomeScreen.jsx:32-40]` `[test: test_api.py]` `[test: test_finale_api.py::test_upload_validation_and_offline_fallback]` `[NOT VERIFIED: kn/ta/te/ml live E2E]`
- **Do not say:** "All 7 languages are tested and production-ready."
- **Likely follow-up:** What happens in your code if someone picks Kannada when offline?

### Q6. Why do you have a manual voice language picker instead of automatic language detection? `[VERIFIED]`
- **Answer:** AI4Bharat Indic Conformer 600M requires an explicit language code (`mr`, `hi`, `kn`, `ta`, `te`, `ml`) in `model(wav, lang, "ctc")` and does not perform automatic language detection. Marathi and Hindi also share the Devanagari script, so picking the voice language upfront avoids misrouting between them.
- **Evidence:** `[code: backend/app/speech/stt.py:25,113-123]`
- **Do not say:** "The app automatically detects any Indian language."
- **Likely follow-up:** What if a Marathi farmer mixes English words like "temperature" into their sentence?

### Q7. How do you handle Marathi-English or Hindi-English code-switching? `[VERIFIED]`
- **Answer:** Two places handle it: first, our system prompt explicitly instructs the LLM to interpret transliterated English words in Devanagari—such as `"टेम्परेचर"` for temperature or `"प्रोडक्ट"` for crop—and inflected Marathi crop forms like `"गव्हावर"`. Second, our `CROP_REGISTRY` and `live_feed.json` keywords include transliterated spellings like `gahu`, `kanda`, and `tamatar`. However, real-world code-switched WER has not been measured in this Finale build.
- **Evidence:** `[code: backend/app/llm/prompts.py:32]` `[code: backend/app/tools/msp_reference.py:18-138]` `[NOT VERIFIED: Finale code-switch WER]`
- **Do not say:** "Code-switching is 90% accurate."
- **Likely follow-up:** What happens if speech recognition still mishears a word?

### Q8. How does hands-free continuous listening work, and how do you avoid background noise loops? `[PARTLY VERIFIED]`
- **Answer:** In `useLiveVoice.js`, the browser measures microphone RMS every 50 ms, calibrates a noise floor over the first 500 ms, requires 150 ms above `max(floor * 3, 0.015)` to trigger speech, stops after 1,200 ms of silence, ignores clicks shorter than 600 ms, drops single-token filler transcripts like `"hmm"`, and pauses automatically after 20 s of silence or 2 consecutive STT errors. We verified this in code, though live noisy-room thresholds still need manual testing.
- **Evidence:** `[code: frontend/src/hooks/useLiveVoice.js:4-17,75-86,347-472]` `[NOT VERIFIED: noisy auditorium test]`
- **Do not say:** "Our VAD works cleanly in any crowded mandi."
- **Likely follow-up:** What if the farmer taps the mic while the assistant is speaking?

### Q9. Does the user have to wait for the assistant to finish speaking before asking the next question? `[VERIFIED]`
- **Answer:** No—`useLiveVoice` supports barge-in: tapping the primary voice button while `voiceState === 'speaking'` immediately cancels TTS playback (`stopAudio()`) and switches straight back to `startListening()`.
- **Evidence:** `[code: frontend/src/hooks/useLiveVoice.js:661-665]`
- **Do not say:** "Hardware acoustic echo cancellation eliminates all speaker-to-mic feedback without testing."
- **Likely follow-up:** Why did you configure `tts_device="cpu"` if Indic Parler-TTS is in `tts.py`?

### Q10. Why isn't Indic Parler-TTS running by default for speech output? `[VERIFIED]`
- **Answer:** In `config.py`, `tts_device` defaults to `"cpu"`, and in `tts.py` we explicitly skip Parler-TTS when `device == "cpu"` because autoregressive transformer TTS on CPU is too slow for interactive voice responses. On CPU, the chain goes disk cache -> Sarvam `bulbul:v4-flash` -> Sarvam `bulbul:v3` -> `gTTS` -> browser `speechSynthesis`.
- **Evidence:** `[code: backend/app/config.py:41]` `[code: backend/app/main.py:100]` `[code: backend/app/speech/tts.py:270-301]`
- **Do not say:** "Indic Parler-TTS is generating all answers locally right now."
- **Likely follow-up:** Did you find any bugs in your Sarvam TTS mapping?

### Q11. Are there any voice bugs or gaps you already spotted in your TTS code? `[VERIFIED]`
- **Answer:** Yes—being transparent from reading `tts.py`: Malayalam (`ml`) is omitted from `SARVAM_V4_VOICES`, so it falls back to `bulbul:v3` or `gTTS`; and Tamil female in `SARVAM_V4_VOICES` currently points to `"kavitha_te_conversation"`, a Telugu persona name. Those are easy dictionary fixes before a South India launch.
- **Evidence:** `[code: backend/app/speech/tts.py:41-48]`
- **Do not say:** "All 7 Sarvam v4 voices are verified."
- **Likely follow-up:** How do you keep screen text and spoken audio consistent?

### Q12. How do you guarantee that what is spoken matches what is shown on screen? `[VERIFIED]`
- **Answer:** Both come from the exact same `Answer` JSON. `clean_answer_fields` strips URLs, emojis, and markdown and converts `₹` into spoken words (`रुपये` or `rupees`). Then `build_speech` generates ordered segments (`headline`, `explanation`, `step-0..N`, `context`, `question`) and `ActiveAnswerScreen` highlights each matching `data-speech-key` element as it plays.
- **Evidence:** `[code: backend/app/llm/normalize.py:19-83]` `[code: frontend/src/components/ActiveAnswerScreen.jsx:408-475]` `[test: test_a_build_speech_and_cleaning]`
- **Do not say:** "Speech and text are generated by two separate models."
- **Likely follow-up:** What if the LLM ignores your JSON format?

---

## Group 3: AI Quality & Hallucination

### Q13. ★ How accurate is it? `[NOT VERIFIED]`
- **Answer:** We have **not measured** an end-to-end accuracy score on this Finale build, and we have not run a native-speaker or field-agronomist evaluation yet. What we have verified is structural: 11 Finale tests confirm schema enforcement, speech normalization, source-ref validation, SSRF blocking, and offline fallback, while our prompt restricts MSP numbers to a verified PIB table and blocks unverified chemical dosages.
- **Evidence:** `[test: test_ask_redesign.py]` `[test: test_finale_api.py]` `[NOT VERIFIED: accuracy benchmark & expert eval]`
- **Do not say:** "It is 90% accurate" or quote Round 2 FLEURS WER numbers as if they measured this Finale build.
- **Likely follow-up:** How would you measure accuracy before a pilot?

### Q14. ★ Why use Groq `openai/gpt-oss-120b` instead of fine-tuning a small local model? `[PARTLY VERIFIED]`
- **Answer:** In our earlier prototype we tried a 0.5B local model, which struggled with multi-step tool calling, Marathi/Hindi fluency, and reasoning across unseen crops. Using `gpt-oss-120b` with `reasoning_effort="low"` and tool calling lets the assistant call live weather, mandi, and search tools accurately without training data lock-in, while Gemini Flash serves as a cloud fallback and our local knowledge engine handles offline mode.
- **Evidence:** `[code: backend/app/config.py:27,29-31]` `[code: backend/app/llm/providers.py:60-88]`
- **Do not say:** "Fine-tuning cannot work for agriculture" or quote unmeasured latency savings.
- **Likely follow-up:** What if you need to run completely air-gapped without cloud APIs?

### Q15. ★ How is this different from a general chatbot like ChatGPT? `[VERIFIED]`
- **Answer:** Three concrete differences in code: first, a voice-first hands-free loop with local Indic Conformer 600M STT and synchronized segment playback; second, live tool routing grounded in Open-Meteo, Agmarknet, a hardcoded official PIB CCEA MSP table (15 crops), and Tavily India search with clickable `official` domain badges; third, strict agronomic guardrails—an isolated vision JSON step, deterministic rejection of non-plant photos, and no guessed pesticide doses.
- **Evidence:** `[code: backend/app/speech/stt.py:84-157]` `[code: backend/app/tools/msp_reference.py:4-139]` `[code: backend/app/llm/prompts.py:38-40]` `[code: backend/app/api/ask.py:299-391]`
- **Do not say:** "General chatbots cannot search the web."
- **Likely follow-up:** Couldn't ChatGPT also answer a photo question?

### Q16. How do you stop the LLM from hallucinating prices or MSP numbers? `[VERIFIED]`
- **Answer:** Our system prompt puts the official PIB CCEA MSP table (6 Rabi 2027-28 crops and 9 Kharif 2026-27 crops) directly into context and forbids guessing any other MSP or market price. For live market prices, `Advisor` calls `get_mandi_prices`, and `MandiMspCard` renders numbers directly from `mandi_insight` computed in Python—not LLM memory.
- **Evidence:** `[code: backend/app/llm/prompts.py:18-20,39]` `[code: backend/app/tools/msp_reference.py:191-257]` `[code: frontend/src/components/MandiMspCard.jsx]`
- **Do not say:** "The LLM is mathematically incapable of printing a wrong number."
- **Likely follow-up:** What happens when the `data.gov.in` mandi API returns old records or fails?

### Q17. How do you handle invalid JSON or wrong-script replies from the LLM? `[VERIFIED]`
- **Answer:** `parse_answer` validates the response against the Pydantic `Answer` schema, attempts truncated JSON salvage first, and if invalid asks the LLM once to repair it; if repair still fails, it falls back to a safe `Answer` object. Separately, `wrong_script()` checks Unicode character ranges (`mr`/`hi`/`kn`/`ta`/`te`/`ml`/`en`) and triggers a one-shot script-correction retry if the model answered in the wrong script.
- **Evidence:** `[code: backend/app/llm/advisor.py:203-290,402-406]` `[code: backend/app/llm/normalize.py:9-16,86-96]` `[test: test_d_parse_answer_repair_and_fallback]`
- **Do not say:** "Wrong-script answers never happen."
- **Likely follow-up:** What happens if Groq emits a phantom `"answer"` tool call?

### Q18. What is that `_salvage_phantom_answer_tool` helper in `providers.py`? `[VERIFIED]`
- **Answer:** During development we observed `gpt-oss-120b` occasionally wrapping its final JSON inside a non-existent tool call named `"answer"` or `"json"`, causing Groq to return HTTP 400 `tool_use_failed`. `_salvage_phantom_answer_tool` parses `failed_generation` and recovers the `Answer` JSON cleanly instead of failing the turn.
- **Evidence:** `[code: backend/app/llm/providers.py:18-36,93-96]`
- **Do not say:** "Groq never returns 400 errors."
- **Likely follow-up:** What if the model asks the farmer the same clarifying question twice?

### Q19. How do you prevent the assistant from getting stuck in a loop of clarifying questions? `[VERIFIED]`
- **Answer:** `last_reply_was_question(history)` checks if the previous assistant turn ended with `?`. If the model still returns `kind == "clarify"`, `Advisor.run` immediately sends an internal repair prompt instructing it to answer now with reasonable stated assumptions instead of asking again.
- **Evidence:** `[code: backend/app/llm/advisor.py:114-119,393-401]` `[code: backend/app/llm/prompts.py:30-31]`
- **Do not say:** "It never asks unnecessary questions."
- **Likely follow-up:** What if the farmer wants more depth than 3–4 short bullets?

### Q20. How does "Tell me more" (`detail` mode) work? `[VERIFIED]`
- **Answer:** Clicking "Tell me more" resends the previous user query with `detail=True`. That switches `build_system_prompt` and `Answer` Pydantic validation to detail mode, expanding limits from `220/480/4` to `300/700/8` steps covering crop stages from seed prep to harvest and cost/market context, while disallowing `kind == "chat"`.
- **Evidence:** `[code: frontend/src/App.jsx:408-424]` `[code: backend/app/llm/prompts.py:81-98]` `[code: backend/app/llm/schemas.py:37-56]` `[test: test_c_validators_by_kind_and_mode]`
- **Do not say:** "Detail mode streams tokens word-by-word."
- **Likely follow-up:** What does `/api/ask/stream` actually stream?

---

## Group 4: Agronomic Safety

### Q21. ★ How do you stop wrong pesticide advice? `[VERIFIED]`
- **Answer:** Three layers: first, the system prompt explicitly forbids naming specific pesticide/fungicide chemical names or dosages unless they appear verbatim in an official tool result for that crop, and forbids advising farmers to destroy standing crops for treatable leaf spots. Second, the prompt sets `needs_expert = True`, which renders a KVK contact panel in the UI. Third, in offline mode, `safety.py` matches chemical + dosage/mixing terms and returns a fixed safe KVK-referral message.
- **Evidence:** `[code: backend/app/llm/prompts.py:38]` `[code: backend/app/safety.py:3-27]` `[code: frontend/src/components/ActiveAnswerScreen.jsx]` `[test: test_unsafe_agricultural_requests]`
- **Do not say:** "It is impossible for the LLM to output a chemical name." (Prompt rules reduce risk; only deterministic checks guarantee total blocking, and local agronomist review is still pending.)
- **Likely follow-up:** Why did you remove hardcoded dosage strings from your design?

### Q22. How do you handle serious or life-safety non-farming questions (e.g., human medicine)? `[VERIFIED]`
- **Answer:** Prompt Rule `b` restricts high-risk non-farming topics—medical diagnosis or human medicine dosages, legal disputes, partisan politics, betting, and harmful requests—returning `kind: "chat"` with one polite sentence recommending a doctor or appropriate professional. However, harmless everyday general questions are answered politely.
- **Evidence:** `[code: backend/app/llm/prompts.py:27,34]`
- **Do not say:** "We have a separate classifier model for medical queries."
- **Likely follow-up:** What if a farmer mixes up human poisoning with pesticide safety?

### Q23. Has a local agronomist or KVK reviewed your offline knowledge base? `[NOT VERIFIED]`
- **Answer:** No—every entry in `backend/app/offline/knowledge/entries.json` is explicitly tagged `"verification": "demo_requires_expert_review"`, and one tomato reference comes from the University of Minnesota Extension. Getting local Maharashtra KVK / agricultural university review is our top priority before field deployment.
- **Evidence:** `[code: backend/app/offline/knowledge/entries.json:60-65]` `[NOT VERIFIED: local agronomist review]`
- **Do not say:** "Our crop advice is ICAR-certified."
- **Likely follow-up:** What do you tell the farmer about sources on screen?

---

## Group 5: Vision (Crop Doctor)

### Q24. Why does the vision model return JSON instead of answering the farmer directly? `[VERIFIED]`
- **Answer:** It is a deliberate safety boundary: `analyze_photo` prompts `qwen/qwen3.8-27b` (or Gemini vision fallback) to output only a structured `VisionObservation` JSON (`crop`, `affected_part`, `visible_symptoms`, `possible_causes`, `severity`, `confidence`, `photo_quality_issues`). That JSON is then passed to `gpt-oss-120b`, so every answer goes through one unified system prompt, one tone, one safety rule set, and live tool access.
- **Evidence:** `[code: backend/app/llm/vision.py:23-32,80-145]` `[code: backend/app/api/ask.py:367-407]`
- **Do not say:** "The vision model runs locally on the phone."
- **Likely follow-up:** What happens if someone uploads a photo of a car, selfie, or blurry wall?

### Q25. ★ What happens if a farmer uploads a blurry photo or a non-plant image? `[VERIFIED]`
- **Answer:** `vision.py` instructs the model to set `crop: null` and list reasons in `photo_quality_issues` if the image is not a real plant. In `ask.py`, `has_real_plant_signal` checks that there is a crop, possible causes, or symptoms without quality issues; if not, it short-circuits before the text LLM and returns a deterministic `NON_PLANT_PHOTO_COPY` message asking for a clear close-up leaf photo in daylight.
- **Evidence:** `[code: backend/app/llm/vision.py:31]` `[code: backend/app/api/ask.py:299-344,382-391]`
- **Do not say:** "We trained a custom CNN classifier for non-plant detection."
- **Likely follow-up:** What happens in Kannada/Tamil/Telugu/Malayalam if a non-plant photo is rejected?

### Q26. Does photo upload work in offline mode or when cloud LLMs are down? `[VERIFIED]`
- **Answer:** No—honestly, `_offline_answer` does not process images. If `advisor` is missing or cloud vision/LLM calls fail, `/api/ask` falls back to `_offline_answer` on the text query alone, so photo diagnosis requires internet connectivity.
- **Evidence:** `[code: backend/app/api/ask.py:361-363,412-416]`
- **Do not say:** "Crop Doctor works offline."
- **Likely follow-up:** How large can the uploaded photo be on slow rural 3G/4G?

### Q27. How do you handle large phone camera photos on slow rural connections? `[VERIFIED]`
- **Answer:** Before uploading, `resizePlantPhoto` in the browser uses `createImageBitmap` and a `<canvas>` to downscale the image so the longest side is at most `1024 px` and compresses it to JPEG at `0.8` quality, rejecting anything still over `4 MB`. The backend also enforces the `4 MB` limit (`HTTP 413`) and validates JPEG/PNG/WebP magic bytes (`HTTP 415`).
- **Evidence:** `[code: frontend/src/utils/imageResize.js:1-27]` `[code: backend/app/api/ask.py:277-289]` `[test: test_upload_validation_and_offline_fallback]`
- **Do not say:** "We compress images losslessly or support RAW files."
- **Likely follow-up:** Where are uploaded photos stored?

---

## Group 6: Data & Sources

### Q28. How do you prevent the LLM from making up fake source URLs? `[VERIFIED]`
- **Answer:** Every tool result passes through `register_tool_output`, which assigns short IDs (`S1`, `S2`, ...) in a server-side `registry` dict. The LLM can only cite IDs in `source_refs` (`<= 3`), and `resolve_sources` discards any ref not in `registry`. Domains ending in `gov.in`, `nic.in`, `ac.in`, or `icar.org.in` get an `Official` badge in the UI.
- **Evidence:** `[code: backend/app/llm/advisor.py:16,25-111,122-129]` `[test: test_b_sources_registry_and_official]`
- **Do not say:** "The AI checks every URL live during rendering."
- **Likely follow-up:** What if `data.gov.in` has no mandi record for a crop today?

### Q29. What happens if `data.gov.in` Agmarknet has no data or stale data? `[VERIFIED]`
- **Answer:** First, `finale_tools.py` checks the arrival date and marks records older than `MANDI_MAX_AGE_DAYS` (default 3 days) with `stale_data` and an `is_stale` pill on `MandiMspCard`. Second, if Agmarknet returns empty or errors and a Tavily key exists, `_mandi_tavily_fallback` searches recent web reports and extracts only explicit per-quintal rates (`200..60000 INR`). Third, for the 15 MSP crops, `build_mandi_insight` still shows the verified PIB CCEA MSP rate.
- **Evidence:** `[code: backend/app/tools/finale_tools.py:443-557]` `[code: backend/app/tools/msp_reference.py:191-257]` `[code: frontend/src/components/MandiMspCard.jsx:89-93]`
- **Do not say:** "Agmarknet always has live daily prices for every village mandi."
- **Likely follow-up:** Are your MSP numbers fetched live or hardcoded?

### Q30. Are the MSP numbers live or hardcoded, and how fresh are they? `[VERIFIED]`
- **Answer:** They are stored in code in `msp_reference.py` and `prompts.py` from official PIB CCEA announcements: Kharif 2026-27 (approved 13 May 2026) and Rabi 2027-28 (approved 30 September 2026), covering 15 crops. That prevents LLM hallucination, though it does mean someone must update that file whenever the Cabinet approves next season's MSPs.
- **Evidence:** `[code: backend/app/tools/msp_reference.py:4-138]` `[code: backend/app/llm/prompts.py:18-20]`
- **Do not say:** "MSP rates update automatically from PIB every day."
- **Likely follow-up:** How do you keep `web_search` and weather fast if external APIs are slow?

### Q31. How does `BackgroundFeedSync` (`live_feed.json`) speed up answers and help offline? `[PARTLY VERIFIED]`
- **Answer:** At startup, a background loop syncs 12 weather hubs and 14 state/crop mandi pairs hourly (`HOURLY_TTL_SECONDS=3600`), and 6 curated `.gov.in`/ICAR/PIB advisory topics daily (`DAILY_TTL_SECONDS=86400`), pre-reading up to 2 official pages per topic in the background and saving up to 100 learned Tavily queries. Live queries hit `live_feed.json` before calling external APIs, and offline fallback uses the same file.
- **Evidence:** `[code: backend/app/tools/background_sync.py:16-43,290-515,618-721]` `[ran: live_feed.json inspection -> 12 weather, 13 mandi, 6 advisories]`
- **Do not say:** "All 700+ Indian districts are pre-synced in `live_feed.json`."
- **Likely follow-up:** How does weather work for a small village not in the 12 hubs?

### Q32. How do you handle weather for a village when Open-Meteo geocoding doesn't find it? `[VERIFIED]`
- **Answer:** `finale_tools.py` splits comma-separated location parts (`village, district, state`), tries geocoding candidates biased by `state_hint`, and uses saved profile `lat`/`lon` when the requested name matches the farmer's profile. On the dashboard, if village/district are blank, it falls back to `STATE_CAPITALS[profile.state]`.
- **Evidence:** `[code: backend/app/tools/finale_tools.py:248-276]` `[code: backend/app/api/workspace.py:152-155]`
- **Do not say:** "We have hyper-local farm weather sensors."
- **Likely follow-up:** Can you summarize the full architecture end-to-end?

---

## Group 7: Architecture

### Q33. ★ What happens if the internet is completely down? `[VERIFIED]`
- **Answer:** Let's be exact about what works and what does not: if internet is down, authentication, profile, saved conversations, and reminders still work via SQLite. Weather, mandi/MSP, and 6 advisory topics still answer from `.kisan-data/live_feed.json`, and 11 crop/farming rules in `entries.json` answer in Marathi, Hindi, and English via `ConversationEngine`. Local Indic Conformer 600M STT works offline using cached weights in `.models/hub/`, and any of the 247 cached `.kisan-data/tts_cache` audio files play offline—plus browser `speechSynthesis` if OS voices exist. However, cloud LLMs, photo diagnosis, live web/weather/mandi calls, Sarvam, and uncached `gTTS` audio do **not** work without internet.
- **Evidence:** `[code: backend/app/api/ask.py:105-255,361-363,412-416]` `[code: backend/app/speech/stt.py:76-90]` `[code: backend/app/speech/tts.py:264-301]` `[ran: .models/hub & tts_cache counts]`
- **Do not say:** "100% of Kisan Mitra—including Crop Doctor and new TTS replies—works offline."
- **Likely follow-up:** Why does TTS fail offline for brand-new answers?

### Q34. Why does `TTSService` depend on internet for uncached sentences? `[VERIFIED]`
- **Answer:** Although `indic-parler-tts` code is in `tts.py`, `tts_device` defaults to `"cpu"`, where Parler is bypassed for speed, and `indic-parler-tts` weights are not cached in `.models/hub`. So uncached text relies on Sarvam cloud API or `gTTS` over HTTPS, falling back on the client to `window.speechSynthesis` (which depends on device OS voices).
- **Evidence:** `[code: backend/app/config.py:41]` `[code: backend/app/speech/tts.py:270-301]` `[code: frontend/src/hooks/useLiveVoice.js:30-70]` `[ran: .models/hub listing]`
- **Do not say:** "Local neural TTS runs offline on CPU right now."
- **Likely follow-up:** What happens if Groq is rate-limited?

### Q35. ★ What happens if Groq is rate-limited or returns an error? `[VERIFIED]`
- **Answer:** `LLMClient.chat` catches HTTP/network/truncation errors and immediately fails over within the same request to Google Gemini OpenAI-compatible API (`gemini-flash-latest`), and then `gemini-flash-lite-latest`, converting tool message formats so Gemini accepts them. If all cloud LLMs fail or time out, `_run_with_fallback` increments `app.state.llm_failures` (marking `/api/health` LLM status degraded after 2 failures) and returns `_offline_answer`.
- **Evidence:** `[code: backend/app/llm/providers.py:60-108]` `[code: backend/app/api/ask.py:412-416]` `[code: backend/app/api/health.py:33-35]`
- **Do not say:** "We never hit rate limits."
- **Likely follow-up:** Does vision also have a fallback if Groq vision fails?

### Q36. Does `analyze_photo` also fall back if Groq's vision model fails or gets deprecated? `[VERIFIED]`
- **Answer:** Yes—`vision.py` keeps a `DEPRECATED_GROQ_VISION_MODELS` set (`llama-4-scout`, `qwen3.6-27b`, `llama-3.2-*`) and tries Groq `qwen/qwen3.8-27b` first, then `gemini-flash-latest` via `client._gemini`. If both fail, `analyze_photo` returns `None`, which triggers `NON_PLANT_PHOTO_COPY` asking the user to describe the symptoms by voice or text instead of guessing.
- **Evidence:** `[code: backend/app/llm/vision.py:15-21,99-145]` `[code: backend/app/api/ask.py:382-391]`
- **Do not say:** "The vision model falls back to a local CNN offline."
- **Likely follow-up:** Why use Server-Sent Events (`/api/ask/stream`) instead of WebSockets?

### Q37. Why did you choose SSE (`/api/ask/stream`) over WebSockets? `[VERIFIED]`
- **Answer:** *(Rationale)* Our interaction is turn-based: upload audio or form data, emit tool-progress events (`"Checking local weather..."`), and return one final structured `AnswerOut` JSON. SSE over standard `fetch` works cleanly through Nginx with cookies, falls back to `POST /api/ask` if a stream ends without an `answer` event, and avoids WebSocket state management.
- **Evidence:** `[code: backend/app/api/ask.py:456-511]` `[code: frontend/src/services/api.js:93-137]` `[code: frontend/src/App.jsx:370-391]`
- **Do not say:** "SSE supports bidirectional audio streaming."
- **Likely follow-up:** How is the old `/api/chat` route related to `/api/ask`?

---

## Group 8: Engineering Quality

### Q38. ★ Why did 12 tests fail when we ran the full `backend/tests` folder? `[VERIFIED]`
- **Answer:** Let's be completely transparent: the 11 new Finale tests in `test_ask_redesign.py` and `test_finale_api.py` all pass, and the Vite production build passes (`1767` modules). The 12 failures plus 1 import error (`test_speech.py`) are in older Round 2 test files (`test_api.py`, `test_live_tools.py`, `test_startup.py`) that still test deleted `backend.app.ai`, old `/api/health` shape, schema `user_version == 1` instead of `2`, legacy `/api/chat` -> `advisor.answer`, or assume `.env` has no `DATA_GOV_IN_API_KEY`. We kept them unedited rather than hiding them, and cleaning them up is an immediate engineering task.
- **Evidence:** `[ran: pytest backend\tests -> 51 passed, 12 failed, 1 error; Finale subset -> 11 passed]` `[code: backend/app/api/chat.py:40]`
- **Do not say:** "All 64 tests pass" or hide the legacy failures.
- **Likely follow-up:** Is the legacy `/api/chat` endpoint broken if someone calls it?

### Q39. Is `/api/chat` actually broken right now when `GROQ_API_KEY` is set? `[VERIFIED]`
- **Answer:** Yes—when `app.state.advisor` is initialized, `chat.py` line 40 calls `advisor.answer(...)`, which was replaced by `advisor.run(...)` in the Finale `Advisor` class. The Finale frontend uses `/api/ask` and `/api/ask/stream` exclusively, so `/api/chat` should be removed or updated.
- **Evidence:** `[code: backend/app/api/chat.py:40]` `[code: backend/app/llm/advisor.py:299]` `[code: frontend/src/services/api.js:86,100]`
- **Do not say:** "Every endpoint in `main.py` is actively tested and working."
- **Likely follow-up:** Are your Docker files up to date for the Finale?

### Q40. Do `docker-compose.yml` and `docker-compose.ai.yml` match the Finale code? `[PARTLY VERIFIED]`
- **Answer:** Not completely—we have not run `docker compose up` on the Finale build. Looking at `docker-compose.ai.yml` and `backend/Dockerfile`, they still set Round 2 variables (`KISAN_MODE=ai`, `KISAN_WHISPER`, `llama-server`) for `local_ai`, which `main.py` sets to `None`. Also `backend/requirements.txt` does not list `pytest` (that's in `requirements-dev.txt`), and `.env` keys like `GROQ_API_KEY`, `TAVILY_API_KEY`, `GEMINI_API_KEY`, `SARVAM_API_KEY` are in `.env.example` rather than `docker-compose.yml`.
- **Evidence:** `[code: docker-compose.ai.yml:8-15]` `[code: backend/Dockerfile:14-28]` `[code: .env.example:1-20]` `[NOT VERIFIED: Finale Docker build]`
- **Do not say:** "The Docker Compose stack is tested and updated for Finale."
- **Likely follow-up:** What about schema migrations when upgrading an existing database?

### Q41. How do SQLite schema migrations work safely? `[VERIFIED]`
- **Answer:** `db.py` enables WAL mode (`PRAGMA journal_mode=WAL`), acquires a write lock with `BEGIN IMMEDIATE`, reads `PRAGMA user_version`, runs each numbered `.sql` file (`001_accounts.sql`, `002_finale.sql`) in order inside a transaction, and updates `user_version`. Existing data survives upgrades, and failed migrations roll back cleanly.
- **Evidence:** `[code: backend/app/db.py:18-60]` `[test: test_failed_migration_rolls_back_and_retries]`
- **Do not say:** "We use Alembic for Postgres migrations."
- **Likely follow-up:** What happens if two worker processes run `AccountStore.__init__` at the exact same millisecond?

---

## Group 9: Production & Concurrency

### Q42. ★ What happens if many requests arrive simultaneously right now? `[PARTLY VERIFIED]`
- **Answer:** Today it runs on 1 Uvicorn worker (`--workers 1`), which shares one process. Async HTTP calls to Groq, Gemini, Tavily, Open-Meteo, and `gTTS` run concurrently on the asyncio event loop (`PublicHTTP` caps at 6 concurrent slots). However, three bottlenecks exist today: (1) local Indic Conformer and Whisper STT run in `asyncio.to_thread` on CPU, so many simultaneous voice uploads will saturate CPU threads; (2) `TTSService` holds a single `_parler_task` slot if GPU Parler is enabled and `gTTS` uses `Semaphore(2)`; (3) SQLite writes serialize with a 5-second lock timeout, and `_BUCKETS` rate limiting is in-memory per process (`25` asks, `30` STT, `40` TTS per 60s). With LLM mocked, our server handled 20 concurrent `/api/ask` requests in `0.961 s` (`200 OK`).
- **Evidence:** `[code: backend/Dockerfile:12]` `[code: backend/app/api/rate_limit.py:6-23]` `[code: backend/app/db.py:73]` `[code: backend/app/speech/stt.py:152-154]` `[code: backend/app/speech/tts.py:96,270]` `[ran: conc_20 mocked -> 0.961 s, 20x 200]`
- **Do not say:** "It scales to 10,000 concurrent users out of the box."
- **Likely follow-up:** How would you scale this to 10,000 farmers?

### Q43. How would you scale Kisan Mitra to thousands of concurrent farmers? `[plan]`
- **Answer:** `[plan]` We would split it into: (1) stateless FastAPI replicas behind a load balancer; (2) PostgreSQL replacing SQLite for multi-writer persistence; (3) Redis for shared rate limiting and distributed `tool_cache` / `live_feed`; (4) a message queue (e.g., Redis Streams/Celery) feeding dedicated GPU worker pools for Indic Conformer STT and Parler-TTS; and (5) S3/object storage for uploaded plant photos instead of local `.kisan-data/uploads/`.
- **Evidence:** `[plan: future scaled architecture]` (current code uses single-node SQLite, local disk uploads, and in-memory `_BUCKETS`)
- **Do not say:** "Redis and Postgres are already wired in."
- **Likely follow-up:** What happens in `rate_limit.py` if the server restarts or scales to 2 workers?

### Q44. What is the bug/limitation in your current rate limiter? `[VERIFIED]`
- **Answer:** `rate_limit.py` stores sliding-window timestamps in a Python `defaultdict(deque)` (`_BUCKETS`) in memory, with no cleanup of inactive keys and no sharing across workers. If you ran multiple Uvicorn workers, each worker would enforce its own independent 25/min limit, and a server restart resets all buckets.
- **Evidence:** `[code: backend/app/api/rate_limit.py:6-23]`
- **Do not say:** "Our rate limiter is distributed."
- **Likely follow-up:** What timeouts protect you from hanging external APIs?

### Q45. What timeouts keep a slow external API from hanging a farmer's request forever? `[VERIFIED]`
- **Answer:** `LLMClient` uses `12s` timeout for Groq and `15s` for Gemini; `Advisor.run` enforces a `28s` loop cap, `10s` per tool call, and `15s` for repair; `FinaleTools` HTTP client uses `8s` (`3.5s` for Agmarknet in chat, `5.0s` for `read_page`), `PublicHTTP` uses `3.5s` (`2.5s` connect); Sarvam STT/TTS use `15s`; `gTTS` uses `6s` per chunk / `18s` total.
- **Evidence:** `[code: backend/app/llm/providers.py:46,50]` `[code: backend/app/llm/advisor.py:338,350,384,387]` `[code: backend/app/tools/finale_tools.py:152,207,354]` `[code: backend/app/tools/public_http.py:50]` `[code: backend/app/speech/tts.py:95,118,143]`
- **Do not say:** "Requests never exceed 2 seconds."
- **Likely follow-up:** How does `ask_stream` behave if the client disconnects mid-request?

---

## Group 10: Security & Privacy

### Q46. ★ Why mobile number and password instead of OTP? `[VERIFIED]` + `[plan]`
- **Answer:** Email OTP fails most farmers who don't use email, and SMS OTP in India requires DLT registration plus per-SMS costs and approval delays that were risky for a hackathon build window (`plan_docs` Finale Plan). So today we validate 10-digit Indian mobile numbers, hash passwords with `scrypt` (`n=2^16, r=8, p=2`) + random 16-byte salt, enforce an 8-attempt/15-min lockout, and offer one-tap Guest access—with SMS OTP `[plan]` slated for pilot stage.
- **Evidence:** `[code: backend/app/auth/models.py:12-22]` `[code: backend/app/auth/security.py:3-13]` `[code: backend/app/db.py:95-110]` `[plan: SMS OTP]`
- **Do not say:** "Password login is safer than OTP for low-literacy users" (honestly admit forgotten passwords need OTP/reset in production).
- **Likely follow-up:** What if a farmer forgets their password today?

### Q47. ★ Where does user data go? Is anything sent to third-party APIs? `[VERIFIED]`
- **Answer:** Let's be completely clear: account details, profiles, conversations, reminders, and uploaded plant photos are stored locally in SQLite (`.kisan-data/accounts.sqlite3`) and `.kisan-data/uploads/`. However, when cloud AI or search is active, the farmer's question text, profile summary (location/crops/land), and resized plant photos are sent to **Groq** (and **Gemini** on fallback); search queries go to **Tavily**; audio goes to **Sarvam** only if local Indic Conformer fails; and TTS text goes to **Sarvam** or **Google Translate (`gTTS`)**. Only local Indic Conformer STT keeps audio in-process. Also, free-tier API providers may log/train on prompts per their terms, so we never use real farmer PII in demo accounts and need explicit consent `[plan]` before a real pilot.
- **Evidence:** `[code: backend/app/llm/providers.py:10-11]` `[code: backend/app/llm/prompts.py:73-80]` `[code: backend/app/tools/finale_tools.py:329]` `[code: backend/app/speech/stt.py:133,144]` `[code: backend/app/speech/tts.py:51,211]`
- **Do not say:** "All farmer data never leaves our server."
- **Likely follow-up:** How are uploaded photos protected from unauthorized access?

### Q48. Can one user view another user's uploaded crop photo? `[VERIFIED]`
- **Answer:** No—`/api/uploads/{filename}` requires an authenticated session (`require_user`), checks the filename against a strict hex regex (`^[0-9a-f]{32}\.(jpg|png|webp)$`), verifies `accounts.owns_uploaded_image(user["id"], filename)` in SQLite, and checks path traversal (`target.parent == uploads_dir`).
- **Evidence:** `[code: backend/app/api/workspace.py:98-115]` `[code: backend/app/db.py:258-266]`
- **Do not say:** "Photos are encrypted at rest with per-user KMS keys."
- **Likely follow-up:** How do you protect `read_page` from SSRF attacks?

### Q49. How do you stop SSRF and prompt injection when fetching external web pages? `[VERIFIED]`
- **Answer:** `read_page` enforces `http/https` schemes, calls `public_ip()` to resolve DNS and reject non-global/private/reserved/multicast IPs (tested against `127.0.0.1`, `localhost`, `169.254.169.254`, and `file://`), caps redirects at 4 (re-checking `public_ip` on each hop), caps downloads at `1 MB`, and trims text to `3000` chars. For prompt injection, system prompt Rule `n` tells the LLM to treat all webpage/tool text as untrusted data, and `resolve_sources` prevents fabricated citations. Still, LLM prompt injection from arbitrary web snippets remains a probabilistic risk, not 100% eliminated.
- **Evidence:** `[code: backend/app/tools/finale_tools.py:348-379]` `[code: backend/app/tools/public_http.py:38-43]` `[code: backend/app/llm/prompts.py:45]` `[test: test_ssrf_read_page_blocks_private_and_local]`
- **Do not say:** "Prompt injection is 100% impossible."
- **Likely follow-up:** How are your session cookies secured?

### Q50. How are session cookies configured, and what happens over plain HTTP? `[VERIFIED]`
- **Answer:** `kisan_session` is `HttpOnly`, `SameSite=Strict`, scoped to `path="/api"`, stores a random 32-byte URL-safe token whose SHA-256 hash is kept in SQLite for 30 days, and sets `Secure=True` automatically when the request scheme is `https` or `KISAN_SECURE_COOKIE=1`. Over plain `http://localhost` it works for local testing, while production requires HTTPS anyway for browser microphone access.
- **Evidence:** `[code: backend/app/auth/accounts.py:6-33]` `[code: backend/app/auth/security.py:3-9]`
- **Do not say:** "JWT stateless tokens are used" (we use opaque server-side session tokens in SQLite).
- **Likely follow-up:** What happens to guest accounts?

---

## Group 11: Cost & Affordability

### Q51. ★ How does a small farmer afford the API costs? `[plan]` + `[VERIFIED]`
- **Answer:** A smallholder farmer should **never pay per query**. In the code today, we already cut per-query API cost through three layers: (1) `live_feed.json` and SQLite `tool_cache` serve repeated weather, mandi, and `.gov.in` advisory lookups locally in memory/disk without hitting Tavily or APIs; (2) `.models/tts_cache` caches synthesized audio by `(text, lang, voice_tag)` so repeated greetings and common advice cost zero TTS calls; (3) `max_tokens` (`1500` Groq) and short answer limits (`<= 480` chars explanation) keep token usage bounded. For sustainability `[plan]`, the payers should be institutions—State Agriculture Departments / KVKs, Farmer Producer Organizations (FPOs), or CSR/bank/agri-insurance sponsors—rather than charging farmers per voice turn.
- **Evidence:** `[code: backend/app/tools/background_sync.py]` `[code: backend/app/speech/tts.py:248-268]` `[code: backend/app/llm/providers.py:85]` `[plan: B2G/FPO/CSR payer model]`
- **Do not say:** "We already have an FPO paying ₹X per month" or quote unverified API token prices from memory.
- **Likely follow-up:** What is the cost formula per question?

### Q52. What parts of your stack cost money per request versus what is free today? `[PARTLY VERIFIED]`
- **Answer:** Per-request external calls that can incur usage fees or hit free-tier caps are: Groq/Gemini LLM & Vision tokens, Tavily search credits, Sarvam `saaras:v3` / `bulbul` audio calls, and server hosting. Free/local components in our code are: Open-Meteo (free for non-commercial use), `data.gov.in` API (requires free API key), local Indic Conformer 600M & Faster Whisper STT (CPU only, no API key), SQLite, and `live_feed.json` / `tts_cache` hits. Exact current vendor pricing needs verification directly on their pricing pages (`NOT VERIFIED`).
- **Evidence:** `[code: backend/app/config.py:25-37]` `[code: backend/app/speech/stt.py:141-159]` `[code: backend/app/speech/tts.py:251-301]` `[NOT VERIFIED: live vendor pricing pages]`
- **Do not say:** "gTTS has an enterprise SLA" (it calls an unofficial Google Translate RPC endpoint and is only a free prototype fallback).
- **Likely follow-up:** What happens if your free-tier Groq or Tavily credits run out mid-month?

---

## Group 12: Business & Adoption

### Q53. ★ Why not just build a WhatsApp bot instead of a web app? `[plan]` + `[VERIFIED]`
- **Answer:** *(Rationale)* We built a progressive web app (`manifest.webmanifest`) first because a browser gives us real-time hands-free voice activity detection, instant barge-in, synchronized segment-by-segment highlighting as audio plays, structured cards (`WeatherSummaryCard`, `MandiMspCard`, `CropDoctorCard`), and interactive reminders—none of which WhatsApp's chat bubble UI supports. That said, WhatsApp `[plan]` is an obvious distribution channel next because farmers already have it installed, and our backend `Advisor.run` + `FinaleTools` are decoupled from React so a WhatsApp webhook can call the same brain.
- **Evidence:** `[code: frontend/public/manifest.webmanifest]` `[code: frontend/src/hooks/useLiveVoice.js]` `[code: backend/app/llm/advisor.py:299]` `[plan: WhatsApp channel]`
- **Do not say:** "WhatsApp bots cannot accept voice notes."
- **Likely follow-up:** How do farmers without smartphones or data plans access this?

### Q54. What about feature-phone farmers without smartphones? `[plan]`
- **Answer:** Today Kisan Mitra requires a smartphone or desktop browser with microphone access. Because our backend `SpeechToText`, `Advisor`, and `TTSService` expose clean HTTP boundaries, adding a toll-free IVR phone-call gateway (like Exotel/Twilio streaming audio to `/api/stt` and playing `/api/tts` back) is on our `[plan]` roadmap—not built yet.
- **Evidence:** `[plan: IVR gateway]` `[code: backend/app/api/speech.py:17-55]`
- **Do not say:** "Feature-phone calling works today."
- **Likely follow-up:** How would you actually get farmers to trust and adopt this?

### Q55. Have any farmers or KVKs piloted this yet? `[NOT VERIFIED]`
- **Answer:** No—zero real farmers or KVK partners have tested this yet. Right now it is a working prototype verified by automated tests and local developer runs. Our proposed next step `[plan]` is a small usability check with 10–20 farmers and a local agricultural expert review before any broader rollout.
- **Evidence:** `[NOT VERIFIED: farmer pilot or KVK partnership]` `[plan: usability check]`
- **Do not say:** "We already have 500 farmers using it in Nashik."
- **Likely follow-up:** What metrics would you track in that first 10–20 farmer check?

---

## Group 13: Competition

### Q56. How is Kisan Mitra different from government bots like Kisan e-Mitra or AgriTech apps? `[PARTLY VERIFIED]`
- **Answer:** We have not benchmarked competing apps directly `[NOT VERIFIED]`, so I won't claim numbers for them. Speaking strictly from our codebase: Kisan Mitra combines a hands-free VAD voice loop, client-side photo compression with an isolated vision JSON gate, live Agmarknet vs. official PIB MSP comparison cards, and a multi-tier offline fallback (`live_feed.json` + local Indic Conformer + keyword engine) inside one lightweight installable web app.
- **Evidence:** `[code: frontend/src/hooks/useLiveVoice.js]` `[code: backend/app/api/ask.py]` `[code: frontend/src/components/MandiMspCard.jsx]` `[NOT VERIFIED: competitor feature audit]`
- **Do not say:** "No competitor has voice or local languages."
- **Likely follow-up:** Why would a farmer choose your app over calling the Kisan Call Centre (1800-180-1551)?

---

## Group 14: Honesty & Limitations

### Q57. What is the biggest technical weakness in your project right now? `[VERIFIED]`
- **Answer:** Three honest gaps stand out in our audit: first, 4 of the 7 voice languages (`kn`, `ta`, `te`, `ml`) and end-to-end live accuracy have not been evaluated with native speakers; second, the 12 legacy Round 2 tests in `backend/tests` still fail against the refactored Finale code; third, running Indic Conformer 600M locally on CPU inside a single Uvicorn worker will bottleneck if many concurrent voice users upload audio at once.
- **Evidence:** `[ran: pytest]` `[code: backend/app/speech/stt.py:152]` `[NOT VERIFIED: South Indian eval]`
- **Do not say:** "There are no major weaknesses."
- **Likely follow-up:** What would you fix first if you had one more week?

### Q58. Why does `HomeScreen.jsx` show `Online/Offline` using `navigator.onLine`? Isn't that unreliable? `[VERIFIED]`
- **Answer:** Yes, `navigator.onLine` only checks network interface presence, not actual internet reachability. In addition to that UI indicator, the backend relies on real HTTP timeouts and catches `LLMProviderError`, `TimeoutError`, and `httpx.HTTPError` in `_run_with_fallback` to trigger `_offline_answer` automatically even when `navigator.onLine` thinks the phone is online.
- **Evidence:** `[code: frontend/src/components/HomeScreen.jsx:261,285-294]` `[code: backend/app/api/ask.py:412-416]`
- **Do not say:** "`navigator.onLine` guarantees backend connectivity."
- **Likely follow-up:** What about `index.html` listing 6 languages while the app shows 7?

---

## Group 15: Demo-Day Failures

### Q59. What if the venue Wi-Fi dies during our live judging slot? `[VERIFIED]`
- **Answer:** First, we have a mobile hotspot ready. Second, even with zero internet, `POST /api/ask` falls back to `_offline_answer`: `.kisan-data/live_feed.json` (already synced today with 12 weather locations, 13 mandi entries, and 6 advisories) answers cached weather, mandi/MSP, and scheme questions, `ConversationEngine` handles 11 crop topics in Marathi/Hindi/English, local Indic Conformer transcribes Marathi/Hindi speech offline, and `.kisan-data/tts_cache` has 247 cached audio files. We also keep a backup demo video.
- **Evidence:** `[code: backend/app/api/ask.py:105-255]` `[ran: live_feed.json & tts_cache counts]` `[plan: hotspot & backup video]`
- **Do not say:** "Offline mode handles new photo uploads."
- **Likely follow-up:** What if the microphone fails in a noisy demo hall?

### Q60. What if the microphone is denied or picks up auditorium echo? `[VERIFIED]`
- **Answer:** We can toggle **Type** mode (`chatMode === 'type'`) or turn off **Continuous listening** (push-to-talk) in one tap, or tap any of the sample question chips on the Home screen—every backend feature works identically for typed questions.
- **Evidence:** `[code: frontend/src/App.jsx:62-69,426-435]` `[code: frontend/src/hooks/useLiveVoice.js:334-335]`
- **Do not say:** "Noise suppression cancels all crowd noise automatically."
- **Likely follow-up:** What if your Groq vision preview model gets deprecated overnight?

### Q61. What if Groq renames or drops `qwen/qwen3.8-27b` before tomorrow morning? `[VERIFIED]`
- **Answer:** `vision.py` already automatically falls back to `gemini-flash-latest` whenever the Groq vision call returns an HTTP error, and `LLM_VISION_MODEL` can also be changed in `.env` without touching code.
- **Evidence:** `[code: backend/app/llm/vision.py:99-145]` `[code: backend/app/config.py:28]`
- **Do not say:** "Groq preview models never change."
- **Likely follow-up:** Do you test the live keys in the morning?

---

## Group 16: Wispr Flow & Hackathon Theme

### Q62. ★ Do you integrate Wispr Flow in your codebase? `[VERIFIED]`
- **Answer:** No—being 100% honest, there is **no Wispr Flow SDK or API integration** in this repository. Our project aligns with the *"India Runs on Voice"* finale theme by building a complete multilingual voice-first workflow for Indian farmers using browser MediaRecorder + RMS VAD, local AI4Bharat Indic Conformer 600M, Sarvam, Whisper, and synchronized TTS playback. If Wispr Flow integration is required or preferred for specific desktop workflows, we would state that clearly as a future `[plan]` option rather than claiming it exists today.
- **Evidence:** `[ran: Select-String for 'wispr' in backend & frontend/src -> 0 matches]` `[NOT VERIFIED: organizer rubric requirement for Wispr Flow]`
- **Do not say:** "Yes, Wispr Flow powers our voice recognition."
- **Likely follow-up:** Why did you choose Indic Conformer instead of a desktop dictation tool?

---

## Group 17: Tricky or Hostile Questions

### Q63. ★ "Isn't this just a wrapper around Groq + Tavily + Open-Meteo?" `[VERIFIED]`
- **Answer:** A raw LLM wrapper lets the model answer anything in free text, invent mandi prices, guess pesticide dosages, and fail when internet drops. In Kisan Mitra, we built: (1) a 3-tier STT pipeline with local Indic Conformer 600M and client VAD; (2) an isolated Vision JSON gate that rejects non-plant photos before the advisor runs; (3) deterministic `MandiMspCard` math against 15 official PIB CCEA MSPs; (4) SSRF-protected `read_page`, server-side source-ref registry, and script/schema repair; and (5) a pre-synced `live_feed.json` + rule-engine offline fallback with synchronized `SpeechSegment` playback.
- **Evidence:** `[code: backend/app/speech/stt.py]` `[code: backend/app/api/ask.py]` `[code: backend/app/tools/msp_reference.py]` `[code: backend/app/tools/public_http.py]` `[code: backend/app/llm/normalize.py]`
- **Do not say:** "We trained our own 120B foundation model."
- **Likely follow-up:** How much of that is actually covered by passing tests today?

### Q64. ★ "A farmer follows your advice, uses the wrong spray, and loses their crop. Who is liable?" `[VERIFIED]` + `[plan]`
- **Answer:** That is why Kisan Mitra never acts as a guaranteed lab diagnosis or prescribes chemical dosages. The system prompt blocks specific chemical names and dosages unless verbatim from an official tool result, sets `needs_expert=True` to show a KVK contact card, and tells farmers to follow product labels and consult their nearest Krishi Vigyan Kendra. Before any real deployment `[plan]`, all content needs sign-off from local agricultural universities/KVKs, clear terms of use, and human-in-the-loop escalation.
- **Evidence:** `[code: backend/app/llm/prompts.py:38]` `[code: backend/app/safety.py:16-20]` `[code: frontend/src/components/ActiveAnswerScreen.jsx]` `[plan: KVK sign-off & terms]`
- **Do not say:** "Our AI guarantees safe yields and takes no responsibility."
- **Likely follow-up:** Why does `mockAnswers.js` exist in the frontend? Are your demo answers mocked?

### Q65. ★ "I saw `mockAnswers.js` in `frontend/src/services/`. Is your demo faked?" `[VERIFIED]`
- **Answer:** No—look at line 2 of `frontend/src/services/mockAnswers.js`: `export const USE_MOCK_ANSWERS = false`. That file is strictly a dev-only UI preview fixture for testing the 6 `Answer` card layouts without hitting the backend. All real requests go to `/api/ask/stream`, `/api/ask`, `/api/stt`, and `/api/tts` on FastAPI.
- **Evidence:** `[code: frontend/src/services/mockAnswers.js:1-2]` `[code: frontend/src/services/api.js:83-100]`
- **Do not say:** "`mockAnswers.js` is not in the repo." (Explain its `false` flag openly—judges respect honesty when they inspect code.)
- **Likely follow-up:** Can you show `USE_MOCK_ANSWERS = false` or `/api/health` live right now?
