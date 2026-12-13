# START HERE (Read this first - 3 minutes)

Tomorrow is the finale. You only need 4 small files:

| # | File | What it is | Time |
|---|------|-----------|------|
| 1 | `1-START-HERE.md` | This file. What to do tonight. | 3 min |
| 2 | `2-MY-SPEECH.md` | What to say on stage (read aloud) | 5 min |
| 3 | `3-QUESTIONS-AND-ANSWERS.md` | 25 questions judges may ask, with easy answers | 10 min |
| 4 | `4-DEMO-STEPS.md` | What to click during the live demo | 3 min |

The old big files in `docs/finale/` are only backup. You do not need to read them.

---

## What is Kisan Mitra? (one simple line)

A farmer **speaks** a question (or sends a **photo of a sick plant**) and the app **answers in the farmer's language, out loud**. It also shows weather, mandi price, and the government MSP price.

---

## What really works (you can say this)

- Voice question -> spoken answer. 
- Photo of a plant -> app checks it and gives safe advice.
- Weather, mandi price, MSP price, reminders.
- If the internet fails, the app still gives saved weather, saved prices and basic crop tips.
- The app never gives pesticide dose. It tells the farmer to meet the KVK (agriculture office).

## What is NOT done (be honest, judges like honesty)

- **Languages:** The app has 7 voice languages (Marathi, Hindi, English, Kannada, Tamil, Telugu, Malayalam). We only tested **Marathi, Hindi, English**. Do not promise the other 4.
- **No accuracy number.** We did not measure it. Never say "90% accurate".
- **No real farmer has tested it yet.** No KVK expert has checked the advice yet.
- **No Wispr Flow** inside our code. We are only matching the "voice" theme.
- **Photo check and new voice replies need internet.**
- **Old tests:** 11 new tests pass. 12 old tests from Round 2 fail (they test old code). The app build also passes.

---

## Do this TONIGHT (30 minutes)

1. Start the app (backend + frontend). Open `http://localhost:3000`.
2. Try 1 voice question in Marathi, 1 in Hindi, 1 in English. If one fails, do NOT show it tomorrow.
3. Upload `crop_images/Wheat.jpg` and check the photo result works.
4. Ask a mandi price question and a weather question.
5. Check the API keys in `.env` still work (Groq, Gemini, Tavily, Sarvam, data.gov.in).
6. Record a **2-minute video** of everything working. This is your backup.
7. Charge laptop and phone. Keep a mobile hotspot ready.

## Do this TOMORROW MORNING (10 minutes)

1. Connect Wi-Fi (and keep hotspot as backup).
2. Start backend and frontend.
3. Test microphone and speaker once.
4. Ask one Marathi question so the voice model warms up.
5. Open the backup video in another tab.

## If something breaks on stage

| Problem | What to do |
|---------|-----------|
| Wi-Fi gone | Use hotspot. Or say: "The app still shows saved weather and prices offline." |
| Mic not working | Click **Type** and type the question |
| Slow answer | Say: "It is checking live sources." |
| Everything crashes | Play the backup video |
