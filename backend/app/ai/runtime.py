import asyncio
import logging
from contextlib import asynccontextmanager

from ..conversation import CROP_NAMES, LANG_INDEX, localized
from ..intent_engine import CROP_ALIASES, identified, normalize
from ..knowledge_service import LocalKnowledge
from ..schemas import ChatRequest, ChatResponse
from .config import AIError, MINILM, Settings
from .generation import Generator, QwenGenerator
from .retrieval import MiniLM, Retriever, VectorIndex
from .transcription import Transcriber, WhisperTranscriber

logger = logging.getLogger(__name__)
MIN_RELEVANCE = 0.49
SEMANTIC_ONLY_RELEVANCE = 0.57
INSUFFICIENT = {
    "mr": "या प्रश्नासाठी पुरेशी माहिती सापडली नाही. पिकाचे नाव आणि शेतात काय दिसत आहे ते सांगा.",
    "hi": "इस सवाल के लिए पर्याप्त जानकारी नहीं मिली। फसल का नाम और खेत में दिख रही समस्या बताएँ।",
    "en": "I couldn't find enough guidance for this question. Tell me the crop and what you see in the field.",
}


class GroundedAnswers:
    def __init__(self, index: Retriever, generator: Generator, knowledge: LocalKnowledge):
        self.index = index
        self.generator = generator
        self.knowledge = knowledge

    def answer(self, request: ChatRequest, baseline: ChatResponse) -> ChatResponse:
        if baseline.needs_clarification or baseline.intent in {"weather", "market_prices", "unsafe"}:
            return baseline
        language = request.language
        topic = None if baseline.intent == "unknown" else baseline.intent
        query = request.message
        entry = self.knowledge.entries.get(baseline.knowledge_id)
        explicit_crop = identified(normalize(query), CROP_ALIASES)
        # Remembered crops give actual farm follow-ups context without making unrelated text look agricultural.
        crop = baseline.crop if topic or explicit_crop else None
        if crop and not explicit_crop:
            query = f"{CROP_NAMES[crop][LANG_INDEX[language]]} {query}"
        if entry and baseline.context_used:
            terms = " ".join(term.rstrip("*") for term in entry.keywords[language][:3])
            query = f"{query} {terms}"
        matches = self.index.search(query, language, crop, topic, limit=3)
        threshold = SEMANTIC_ONLY_RELEVANCE if topic is None else MIN_RELEVANCE
        relevant = [match for match in matches if match.score >= threshold
                    and (entry is None or match.document.entry_id == entry.id)]
        if not relevant:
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


class LocalAI:
    def __init__(self, settings: Settings, knowledge: LocalKnowledge):
        self.settings = settings
        self.transcriber: Transcriber = WhisperTranscriber(settings)
        self.embedder = MiniLM(settings)
        self.index = VectorIndex(knowledge, self.embedder, settings.cache, f"{MINILM[1]}:{settings.minilm_file}")
        self.generator = QwenGenerator(settings)
        self.answers = GroundedAnswers(self.index, self.generator, knowledge)
        self.job = None
        self.slot = asyncio.Lock()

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
