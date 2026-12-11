import asyncio

from ..config import AppSettings
from ..speech.tts import SpeechRequest, TTSService

DEMO_LINES = [
    ("mr", "नमस्कार शेतकरी मित्रांनो! आज नाशिकमध्ये हवामान कोरडे आहे."),
    ("mr", "माझ्या टोमॅटोच्या पानांवर पिवळे डाग पडत आहेत."),
    ("hi", "नमस्कार किसान भाइयों! आज मौसम साफ है।"),
    ("en", "Hello! Ask me about crops, weather, or mandi prices."),
]


async def main():
    s = AppSettings()
    tts = TTSService(
        sarvam_key=s.sarvam_key.get_secret_value(),
        hf_token=s.hf_token.get_secret_value(),
        model_cache=s.model_cache,
        first_sentence_timeout=s.tts_first_sentence_timeout,
    )
    try:
        for lang, text in DEMO_LINES:
            _, ctype, engine = await tts.synthesize(SpeechRequest(text=text, lang=lang), allow_parler=False)
            print(f"[{lang}] cached via {engine} ({ctype})")
    finally:
        await tts.close()


if __name__ == "__main__":
    asyncio.run(main())
