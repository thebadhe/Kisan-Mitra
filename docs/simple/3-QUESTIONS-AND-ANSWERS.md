# QUESTIONS JUDGES MAY ASK (with easy answers)

Each answer is short. Say it in your own words. Rule: **if you don't know, say "we have not tested that yet."**

---

## About the idea

**1. Who is this for?**
Farmers who find typing hard and want to just speak. One app gives weather, prices and crop help.

**2. What about farmers who cannot read?**
The app speaks the answer aloud and highlights the text. But someone may need to help with sign-in the first time. We have not tested with such farmers yet.

**3. How is this different from ChatGPT?**
Three things: it works by voice in Indian languages, it uses real data (weather, mandi price, official MSP) instead of guessing, and it has safety rules: no pesticide dose, and it sends the farmer to the KVK.

---

## About languages

**4. Which languages did you test?**
Marathi, Hindi and English. The app also has Kannada, Tamil, Telugu and Malayalam, but we have not tested them yet.

**5. Why does the user choose the language manually?**
Our Indian speech model needs to be told the language. Marathi and Hindi look the same in writing, so choosing first avoids mistakes.

---

## About accuracy and safety

**6. How accurate is it?** *(Very important)*
We have not measured accuracy yet. Please do not expect a number from us. We have tested that the answers follow our safety rules and the structure is correct.

**7. How do you stop wrong pesticide advice?**
The AI is told never to give pesticide names or doses. It always says "meet your KVK". An offline safety filter also blocks dose questions.

**8. Has an agriculture expert checked the advice?**
Not yet. All our saved tips are marked "needs expert review". This is our first next step.

**9. What if someone sends a photo that is not a plant?**
The vision AI says it is not a plant, and the app asks for a clear leaf photo. It does not guess.

**10. How do you stop the AI from making up prices?**
The MSP prices are fixed in our code from the official government list. Market prices come from the government data site. The AI cannot invent them.

---

## About internet and failure

**11. What if the internet is down?**
Works offline: saved weather, saved prices, official MSP, 11 basic crop tips, reminders, chat history, and the local voice-to-text.
Needs internet: photo check, new AI answers, and new spoken replies that were not saved before.

**12. What if the main AI (Groq) is busy or stops?**
The app automatically switches to Google Gemini. If that also fails, it uses the offline answers.

---

## About scale and cost

**13. What if many people use it at the same time?**
Right now it runs on one server, so it is made for a demo, not for thousands of users. We tested the server part with a fake AI: 20 requests at once all worked. To grow, we would move to a bigger database, shared limits, and separate voice servers. That is a plan, not built yet.

**14. How will a farmer pay for this?**
The farmer should not pay per question. We imagine the government, KVKs, farmer groups (FPOs), banks or insurance companies paying. This is only an idea. No partner exists yet.

**15. What costs money in the app?**
The AI answers, web search, cloud voice, and the server. We save money by saving weather, prices and audio so we do not ask again and again.

---

## About security and data

**16. Why mobile number and password, not OTP?**
SMS OTP in India needs registration and costs money per SMS. It was too slow to set up for this hackathon. We plan to add it later. Passwords are stored safely (hashed). Guest mode is also available.

**17. Where does the farmer's data go?**
Account, chat, reminders and photos are stored on our own server. But the question text, farm location and photo are sent to the AI services (Groq / Gemini) to get an answer. Today we only use demo data. Before real farmers use it, we need a clear consent message.

**18. Can someone see another farmer's photo?**
No. A photo can only be opened by the person who uploaded it.

---

## About the team and honesty

**19. Why not a WhatsApp bot?**
A web app lets us do live voice, highlight the words being read, and show cards for weather and prices. WhatsApp is a good next step because farmers already use it.

**20. What about farmers without smartphones?**
Not covered today. A phone-call (IVR) service is in our plan.

**21. Do you use Wispr Flow?**
No. There is no Wispr Flow in our code. We follow the "India runs on voice" theme with our own voice features.

**22. Has any farmer used it?**
No. It is a working prototype. Next we want to test with 10-20 farmers.

**23. What is the biggest weakness?**
Four languages untested, no real farmer testing yet, and 12 old tests from the earlier round fail because they test old code.

**24. Is the demo real or fake?** *(Someone may find `mockAnswers.js`)*
It is real. That file is only for design previews and it is switched off (`USE_MOCK_ANSWERS = false`).

**25. Isn't this just Groq + Tavily + Open-Meteo put together?**
Those are the building blocks. Our work is the voice flow, the safe photo check, the official MSP comparison, the safety rules, the checks on sources, and the offline backup.

---

## Golden rules

- Never say a number you did not measure.
- Never say "works offline" for the photo check.
- Never say all 7 languages are tested.
- Say "we have not tested that yet" - it is a good answer.
