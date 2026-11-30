import argparse
import threading
from pathlib import Path
from time import perf_counter

from ..conversation import ConversationEngine
from ..knowledge_service import LocalKnowledge
from ..schemas import ChatRequest
from .config import Settings
from .runtime import LocalAI

CASES = [
    ("टोमॅटोच्या जुन्या पानांवर पिवळे ठिपके दिसतात", "mr", "tomato", "leaf-spots"),
    ("कांद्याच्या शेतात पाणी साचले आहे", "mr", "onion", "excess-water"),
    ("माती खूप कोरडी आहे, पाणी कधी द्यावे?", "mr", None, "dry-soil"),
    ("माती परीक्षण कसे करून घ्यावे?", "mr", None, "soil-test"),
    ("कापसाची झाडे सकाळी कोमेजतात", "mr", "cotton", "wilting"),
    ("टमाटर के पत्तों पर पीले धब्बे दिखते हैं", "hi", "tomato", "leaf-spots"),
    ("गन्ने के खेत में पानी जमा हो गया है", "hi", "sugarcane", "excess-water"),
    ("मैं मिट्टी की जाँच कैसे करा सकता हूँ", "hi", None, "soil-test"),
    ("सोयाबीन के पत्तों में छेद और कीड़े हैं", "hi", "soybean", "pests"),
    ("कपास की फसल की देखभाल कैसे करें?", "hi", "cotton", "crop-care"),
    ("tomato च्या पानांवर yellow spots आहेत", "mr", "tomato", "leaf-spots"),
    ("onion पिकात पाणी साचले आहे, soil खूप ओली", "mr", "onion", "excess-water"),
    ("soybean की leaves में कीड़े और holes हैं", "hi", "soybean", "pests"),
    ("cotton झाडे सुरुवातीपासून wilt होत आहेत", "mr", "cotton", "wilting"),
    ("गन्ने के लिए fertilizer कब और कैसे चुनें", "hi", "sugarcane", "fertilizer"),
]


def process_rss(process):
    import psutil

    try:
        children = process.children(recursive=True)
    except psutil.Error:
        children = []
    used = 0
    for item in [process, *children]:
        try:
            used += item.memory_info().rss
        except psutil.Error:
            continue
    return used


def main():
    import psutil

    parser = argparse.ArgumentParser(description="Evaluate warmed MiniLM retrieval and measure CPU process memory")
    parser.add_argument("--audio", type=Path, help="Optional <=28s audio file to measure with Whisper")
    parser.add_argument("--audio-language", choices=("mr", "hi", "en"), default="mr")
    args = parser.parse_args()
    knowledge = LocalKnowledge()
    runtime = LocalAI(Settings.from_env(), knowledge)
    process = psutil.Process()
    maximum = [process_rss(process)]
    finished = threading.Event()

    def sample():
        while not finished.wait(.05):
            maximum[0] = max(maximum[0], process_rss(process))

    def memory(stage):
        print(f"{stage} RSS: {process_rss(process) / 1048576:.1f} MiB", flush=True)

    worker = threading.Thread(target=sample, daemon=True)
    worker.start()
    correct = 0
    top_three = 0
    try:
        print(f"RAM visible to Python: {psutil.virtual_memory().total / 1048576:.0f} MiB", flush=True)
        memory("Before models")
        if args.audio:
            start = perf_counter()
            speech = runtime.transcribe(args.audio.read_bytes(), args.audio_language)
            print(f"{speech.speech_provider} including first model load: {perf_counter() - start:.2f}s; {speech}", flush=True)
            if not speech.transcript:
                raise RuntimeError("The speech provider returned an empty transcript for the supplied recording")
            start = perf_counter()
            runtime.transcribe(args.audio.read_bytes(), args.audio_language)
            print(f"{speech.speech_provider} warm: {perf_counter() - start:.2f}s", flush=True)
            memory("After transcription")

        start = perf_counter()
        for query, language, crop, expected in CASES:
            result = runtime.index.search(query, language, crop)
            ids = [match.document.entry_id for match in result]
            correct += ids[0] == expected
            top_three += expected in ids
            scores = ", ".join(f"{match.document.entry_id}={match.score:.2f}" for match in result)
            print(f"{language} | expected {expected:13} | {scores}", flush=True)
        print(f"Retrieval: top-1 {correct}/{len(CASES)}, top-3 {top_three}/{len(CASES)} in {perf_counter() - start:.2f}s", flush=True)
        memory("After MiniLM")

        engine = ConversationEngine(knowledge)
        first = ChatRequest(session_id="benchmark", language="mr", message="माझ्या टोमॅटोच्या पानांवर पिवळे डाग आहेत.")
        assert runtime.answers.answer(first, engine.chat(first)).needs_clarification
        followup = ChatRequest(session_id="benchmark", language="mr", message="जुन्या पानांवर आहेत.")
        baseline = engine.chat(followup)
        for label in ("first generation", "warm generation"):
            start = perf_counter()
            generated = runtime.answers.answer(followup, baseline)
            assert generated.response_provider == "qwen_grounded"
            assert generated.crop == "tomato" and generated.sources
            print(f"Qwen {label}: {perf_counter() - start:.2f}s | {generated.answer}", flush=True)
        memory("All used providers")
    finally:
        maximum[0] = max(maximum[0], process_rss(process))
        finished.set()
        worker.join()
        runtime.generator.close()
        print(f"Peak combined RSS sampled every 50 ms: {maximum[0] / 1048576:.1f} MiB", flush=True)
    if top_three < 10:
        raise SystemExit("Retrieval did not find the expected entry in the top 3 for at least 10 questions")


if __name__ == "__main__":
    main()
