# Verification

The Windows project uses its own Python 3.12.16 virtual environment. The backend test suite ran 28 tests covering the API, multilingual crop follow-ups, weather and market fallbacks, agricultural safety, session reset, model failure, and audio upload validation. The Vite production build passed.

## Docker and browser checks

- Both Compose configurations built and both services reported healthy. The application and API were reachable through Nginx on port 3000. Local AI started and answered with its persistent cache in offline mode.
- Chrome browser automation completed the Marathi tomato follow-up and session reset in both modes. Default mode additionally exercised a controlled low-confidence Web Speech result, the missing Marathi voice message and a 360 px layout.
- In Local AI mode, a prerecorded audio stream entered a real browser MediaRecorder session and was sent to the live Whisper endpoint. Whisper returned an inaccurate transcript for a 7.32-second FLEURS Marathi validation sample and correctly required confirmation at low confidence. [Google FLEURS](https://huggingface.co/datasets/google/fleurs)
- A physical microphone, external browser speech service and actual Marathi/Hindi speech playback still need a check on the presentation device. Use the [demo script](demo-script.md).

## Local AI benchmark

The benchmark ran with cached model files, two CPU inference threads, Whisper Base, ONNX MiniLM INT8 and Qwen Q4_K_M. The Windows execution host used an Intel Core i3-1115G4 and reported 16,086 MiB of total RAM. The target 8 GB laptop needs its own latency and memory check.

| Measurement | Result |
| --- | --- |
| MiniLM retrieval on 15 Marathi, Hindi and mixed-language examples | 13/15 top-1, 15/15 top-3 |
| Whisper first request on an 11-second English fixture, including first model load | 8.85 s |
| Whisper repeat on the same fixture | 4.50 s |
| First and warm Qwen grounded Marathi follow-up | 8.49 s and 2.25 s |
| Combined Python and llama.cpp peak resident memory | 1,176.7 MiB (about 1.15 GiB) |

Memory was sampled every 50 ms and includes the two processes, with Docker, the browser and the operating system outside this measurement. The English speech is the public JFK test clip from the Whisper repository. [Whisper test fixture](https://github.com/openai/whisper/blob/main/tests/jfk.flac)

## Visual asset

The built-in ImageGen tool created [the welcome-panel farm image](../frontend/public/maharashtra-fields.jpg).

> Photorealistic editorial landscape of smallholder farm fields in Maharashtra, India, warm early-morning light, low green hills softly layered on the horizon, a few field trees and green vegetable rows across the foreground, natural olive and forest greens. Wide 3:2 framing for a web welcome-panel background, with the strongest photographic detail on the right. No text, logos, buildings, or people.
