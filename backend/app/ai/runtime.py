import asyncio
import logging
from contextlib import asynccontextmanager

from ..conversation import CROP_NAMES, LANG_INDEX, localized
from ..intent_engine import CROP_ALIASES, agriculture_related, identified, matches, normalize, requests_current_info
from ..knowledge_service import LocalKnowledge
from ..safety import CHEMICALS, unsafe_request
from ..schemas import ChatRequest, ChatResponse
from .audio import Transcriber
from .config import AIError, MINILM, Settings
from .embeddings import MiniLM
from .indic_conformer import INDIC_LANGUAGES, IndicTranscriber
from .llm import Generator, QwenGenerator
from .retriever import Retriever, VectorIndex
from .whisper import WhisperTranscriber

logger = logging.getLogger(__name__)
MIN_RELEVANCE = 0.49
SEMANTIC_ONLY_RELEVANCE = 0.57
INSUFFICIENT = {
    "mr": "या प्रश्नासाठी पुरेशी माहिती सापडली नाही. पिकाचे नाव आणि शेतात काय दिसत आहे ते सांगा.",
    "hi": "इस सवाल के लिए पर्याप्त जानकारी नहीं मिली। फसल का नाम और खेत में दिख रही समस्या बताएँ।",
    "en": "I couldn't find enough guidance for this question. Tell me the crop and what you see in the field.",
}
UNVERIFIED_LIVE = {
    "mr": "या प्रश्नासाठी अद्ययावत माहितीची पडताळणी करता आली नाही. संबंधित अधिकृत स्रोत तपासा.",
    "hi": "इस सवाल की ताज़ा जानकारी सत्यापित नहीं हो सकी। संबंधित आधिकारिक स्रोत देखें।",
    "en": "I couldn't verify the latest information for that question. Check the relevant official source.",
}
DEFINITIONS = ("what is", "what are", "define", "explain", "म्हणजे काय", "काय असत*", "समजावून", "क्या है", "क्या होते")
CREATIVE_REQUESTS = ("welcome message", "write a poem", "tell a joke", "विनोद*", "स्वागत संदेश", "स्वागत संदेश लिख*", "चुटकुल*")
FIELD_DECISIONS = (
    *CHEMICALS, "dosage*", "how to treat", "how to grow", "how to plant", "disease*", "symptom*", "doses",
    "which fertilizer", "किती खत", "कोणते खत", "रोग*", "उपचार*", "लागवड कशी",
    "कितनी खाद", "कौन सी खाद", "फसल बो", "इलाज*",
)


class GroundedAnswers:
    def __init__(self, index: Retriever, generator: Generator, knowledge: LocalKnowledge):
        self.index = index
        self.generator = generator
        self.knowledge = knowledge

    def answer(self, request: ChatRequest, baseline: ChatResponse) -> ChatResponse:
        if baseline.needs_clarification or baseline.intent in {"weather", "market_prices", "unsafe", "general"}:
            return baseline
        language = request.language
        topic = None if baseline.intent == "unknown" else baseline.intent
        query = request.message
        entry = self.knowledge.entries.get(baseline.knowledge_id)
        tokens = normalize(query)
        explicit_crop = identified(tokens, CROP_ALIASES)
        if topic is None:
            field_decision = any(matches(tokens, term) for term in FIELD_DECISIONS)
            creative = any(matches(tokens, term) for term in CREATIVE_REQUESTS)
            if not explicit_crop and not field_decision and (creative or not agriculture_related(tokens)):
                return self.general_answer(request, baseline, tokens)
        # Remembered crops give actual farm follow-ups context without making unrelated text look agricultural.
        crop = baseline.crop if topic or explicit_crop else None
        if crop and not explicit_crop:
            query = f"{CROP_NAMES[crop][LANG_INDEX[language]]} {query}"
        if entry and baseline.context_used:
            terms = " ".join(term.rstrip("*") for term in entry.keywords[language][:3])
            query = f"{query} {terms}"
        candidates = self.index.search(query, language, crop, topic, limit=3)
        threshold = SEMANTIC_ONLY_RELEVANCE if topic is None else MIN_RELEVANCE
        relevant = [match for match in candidates if match.score >= threshold
                    and (entry is None or match.document.entry_id == entry.id)]
        if not relevant:
            if topic is None and not field_decision and any(matches(tokens, term) for term in DEFINITIONS):
                return self.general_answer(request, baseline, tokens)
            return baseline.model_copy(update={"answer": INSUFFICIENT[language], "intent": "unknown",
                                               "crop": crop, "sources": [], "knowledge_id": None,
                                               "needs_clarification": True,
                                               "response_provider": "insufficient_evidence"})
        first = relevant[0]
        relevant = [match for match in relevant if match.document.topic == first.document.topic
                    and match.score >= first.score - 0.09]
        passages = [(sentence, match.document) for match in relevant for sentence in match.document.content][:6]
        selected = self.generator.select(query, [sentence for sentence, _ in passages])
        # Only exact passages from the demonstration corpus may reach the farmer.
        steps = [passages[index][0] for index in selected]
        documents = [passages[index][1] for index in selected]
        sources = {doc.source.url: doc.source for doc in documents if doc.source}
        if crop and baseline.context_used:
            steps.insert(0, localized("context", language, crop=CROP_NAMES[crop][LANG_INDEX[language]]))
        if documents[0].topic == "crop_disease":
            steps.append(self.knowledge.get(documents[0].entry_id).escalation[language])
        return baseline.model_copy(update={
            "answer": " ".join(steps), "intent": documents[0].topic, "sources": list(sources.values()),
            "response_provider": "qwen_grounded", "knowledge_id": documents[0].entry_id,
        })

    def general_answer(self, request, baseline, tokens):
        updates = {"intent": "general", "crop": None, "context_used": False, "sources": []}
        if requests_current_info(tokens):
            return baseline.model_copy(update=updates | {
                "answer": UNVERIFIED_LIVE[request.language], "response_provider": "conversation",
            })
        answer = self.generator.answer_general(request.message, request.language)
        if unsafe_request(normalize(answer)):
            return baseline.model_copy(update=updates | {
                "answer": INSUFFICIENT[request.language], "response_provider": "insufficient_evidence",
                "needs_clarification": True,
            })
        return baseline.model_copy(update=updates | {"answer": answer, "response_provider": "qwen_general"})


class LocalAI:
    def __init__(self, settings: Settings, knowledge: LocalKnowledge):
        self.settings = settings
        whisper = WhisperTranscriber(settings)
        indic = IndicTranscriber(settings)
        self.transcribers: dict[str, Transcriber] = dict.fromkeys(INDIC_LANGUAGES, indic) | {"en": whisper}
        self.speech_providers = dict.fromkeys(INDIC_LANGUAGES, "indic-conformer") | {
            "en": f"faster-whisper-{settings.whisper}",
        }
        self.embedder = MiniLM(settings)
        self.index = VectorIndex(knowledge, self.embedder, settings.cache, f"{MINILM[1]}:{settings.minilm_file}")
        self.generator = QwenGenerator(settings)
        self.answers = GroundedAnswers(self.index, self.generator, knowledge)
        self.job = None
        self.slot = asyncio.Lock()

    def transcribe(self, data: bytes, language: str):
        return self.transcribers[language].transcribe(data, language)

    @asynccontextmanager
    async def reserve(self):
        if self.slot.locked() or (self.job is not None and not self.job.done()):
            raise AIError("ai_busy", 429)
        async with self.slot:
            yield

    async def run(self, function, *args):
        if self.job is not None and not self.job.done():
            raise AIError("ai_busy", 429)
        job = asyncio.get_running_loop().run_in_executor(None, self._invoke, function, args)
        self.job = job
        # A native library may still be computing after an HTTP timeout. Keep the single slot
        # occupied until the job finishes, even if the browser disconnects.
        job.add_done_callback(self._finished)
        try:
            return await asyncio.wait_for(asyncio.shield(job), timeout=self.settings.timeout)
        except TimeoutError as exc:
            raise AIError("ai_timeout", 504) from exc

    @staticmethod
    def _finished(job):
        if not job.cancelled():
            job.exception()

    @staticmethod
    def _invoke(function, args):
        try:
            return function(*args)
        except AIError:
            raise
        except MemoryError as exc:
            raise AIError("model_memory") from exc
        except Exception as exc:
            logger.exception("Local AI request failed")
            message = str(exc).casefold()
            if any(marker in message for marker in ("out of memory", "bad_alloc", "failed to allocate", "not enough memory")):
                raise AIError("model_memory") from exc
            raise AIError("model_unavailable") from exc

    async def close(self):
        if self.job is not None and not self.job.done():
            try:
                await asyncio.shield(self.job)
            except AIError:
                pass
        self.generator.close()
