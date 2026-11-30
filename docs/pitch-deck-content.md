# Pitch deck content

## 1. The problem

Small and marginal farmers often need help interpreting field symptoms while working. Text-heavy interfaces, typing in a regional language and unreliable connectivity can make that help harder to use.

## 2. The prototype

Kisan Mitra gives farmers a large microphone, three language choices and short, spoken guidance. The app asks a specific follow-up and remembers the crop from the first turn. Show the Marathi tomato conversation live.

## 3. How it works

Default mode uses browser speech recognition and a small agricultural knowledge base with no mandatory model downloads. Local AI uses Indic Conformer for Marathi and Hindi and Faster Whisper for English. MiniLM retrieves relevant guidance and Qwen2.5-0.5B-Instruct through llama.cpp selects validated passages. Both modes use gTTS online and try a matching browser voice if playback fails.

## 4. Live data and safeguards

Both modes can check weather by village or district and find official pages for farmer schemes. The app shows the source, date and retrieval time. The optional AGMARKNET integration shows dated mandi reports when data.gov.in credentials are configured. Otherwise it gives the official link. The crop guidance is demonstration content and requires review by local agricultural experts.

## 5. Demo and verification

Show the two-turn Marathi tomato conversation, play the reply and check a live weather query. Report software tests and physical-device trials separately. [Three-minute run of show](demo-script.md) · [Current verification](verification.md)

## 6. Proposed Maharashtra pilot

| Stage | Proposed scope | What to measure |
| --- | --- | --- |
| Usability | 10–20 farmers, with local groups and Krishi Vigyan Kendras | Voice activation, Marathi transcript corrections, resolved questions, and perceived usefulness |
| Expert and field validation | Agricultural experts review representative answers, including uncertain or hazardous questions | Expert-reviewed accuracy and whether escalation was appropriate |
| Expansion | Approximately 500 farmers across several villages | Recognition success, question resolution, farmer satisfaction and regular use |

The proposed three-month targets are 70% regular use and 70% reported usefulness. These are pilot objectives. Track both measures separately.
