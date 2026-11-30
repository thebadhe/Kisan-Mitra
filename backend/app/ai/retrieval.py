import hashlib
import json
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from ..conversation import CROP_NAMES, LANG_INDEX
from ..intent_engine import normalize
from ..knowledge_service import LocalKnowledge
from ..schemas import Source
from .config import MINILM, Settings, model_file

DIMENSIONS = 384


@dataclass(frozen=True)
class Document:
    id: str
    entry_id: str
    crop: tuple[str, ...]
    topic: str
    language: str
    queries: tuple[str, ...]
    content: tuple[str, ...]
    source_title: str
    source: Source | None
    verification: str


@dataclass(frozen=True)
class Match:
    document: Document
    score: float


class Embedder(Protocol):
    def encode(self, texts: list[str]): ...


class Retriever(Protocol):
    def search(self, query: str, language: str, crop: str | None = None,
               topic: str | None = None, *, limit: int = 3) -> list[Match]: ...


def passages(text: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in re.split(r"(?<=[.!?।])\s+", text.strip()) if part.strip())


def search_text(message: str) -> str:
    return " ".join(normalize(message))


def documents_from(knowledge: LocalKnowledge) -> dict[str, Document]:
    documents = {}
    for entry in knowledge.entries.values():
        for language, action in entry.actions.items():
            names = [CROP_NAMES[crop][LANG_INDEX[language]] for crop in entry.crop if crop in CROP_NAMES]
            keywords = [term.rstrip("*") for term in entry.keywords[language]]
            description = entry.clarification[language] if entry.clarification else ""
            terms = " ".join([*names, *keywords, description, action])
            examples = (*entry.semantic_examples[language], terms)
            doc = Document(f"{entry.id}.{language}", entry.id, tuple(entry.crop), entry.intent, language,
                           tuple(search_text(query) for query in examples), passages(action),
                           entry.source.label if entry.source else "Kisan Mitra demonstration guidance",
                           entry.source, entry.verification)
            documents[doc.id] = doc
    return documents


class MiniLM:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.tokenizer = None
        self.session = None

    def preload(self):
        if self.session is not None:
            return
        import onnxruntime as ort
        from tokenizers import Tokenizer

        tokenizer = Tokenizer.from_file(model_file(self.settings, MINILM, "tokenizer.json"))
        tokenizer.enable_truncation(max_length=128)
        tokenizer.enable_padding(pad_id=tokenizer.token_to_id("<pad>"), pad_token="<pad>")
        options = ort.SessionOptions()
        options.intra_op_num_threads = self.settings.threads
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        path = model_file(self.settings, MINILM, f"onnx/{self.settings.minilm_file}")
        self.session = ort.InferenceSession(path, sess_options=options, providers=["CPUExecutionProvider"])
        self.tokenizer = tokenizer

    def encode(self, texts: list[str]):
        import numpy as np

        self.preload()
        tokens = self.tokenizer.encode_batch(texts)
        mask = np.asarray([token.attention_mask for token in tokens], dtype=np.int64)
        tensors = {
            "attention_mask": mask,
            "input_ids": np.asarray([token.ids for token in tokens], dtype=np.int64),
            "token_type_ids": np.asarray([token.type_ids for token in tokens], dtype=np.int64),
        }
        inputs = {item.name: tensors[item.name] for item in self.session.get_inputs()}
        hidden = self.session.run(["last_hidden_state"], inputs)[0]
        weights = mask[..., None].astype(np.float32)
        pooled = (hidden * weights).sum(axis=1) / np.maximum(weights.sum(axis=1), 1)
        norm = np.linalg.norm(pooled, axis=1, keepdims=True)
        return (pooled / np.maximum(norm, 1e-9)).astype(np.float32)


class VectorIndex:
    def __init__(self, knowledge: LocalKnowledge, embedder: Embedder, cache: Path, model_key: str):
        self.documents = documents_from(knowledge)
        self.rows = [(doc.id, query) for doc in self.documents.values() for query in doc.queries]
        self.embedder = embedder
        self.vectors = None
        fingerprint = json.dumps(
            {"model": model_key, "pooling": "mean-v1", "rows": self.rows},
            ensure_ascii=False, separators=(",", ":"),
        ).encode()
        self.metadata = hashlib.sha256(fingerprint).hexdigest()
        self.path = cache / "index" / f"{self.metadata[:16]}.npz"

    def precompute(self):
        import numpy as np

        if self.vectors is not None:
            return self.vectors
        try:
            with np.load(self.path, allow_pickle=False) as data:
                vectors = data["vectors"]
                if (data["fingerprint"].item() == self.metadata and vectors.dtype == np.float32
                        and vectors.shape == (len(self.rows), DIMENSIONS) and np.isfinite(vectors).all()):
                    self.vectors = vectors
                    return self.vectors
        except (OSError, ValueError, KeyError):
            pass
        inputs = [query for _, query in self.rows]
        self.vectors = np.concatenate([self.embedder.encode(inputs[i:i + 8]) for i in range(0, len(inputs), 8)])
        if self.vectors.shape != (len(inputs), DIMENSIONS):
            self.vectors = None
            raise ValueError("Unexpected MiniLM embedding dimension")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=self.path.parent, delete=False, suffix=".npz") as handle:
            temporary = Path(handle.name)
        try:
            np.savez(temporary, vectors=self.vectors, fingerprint=self.metadata,
                     document_ids=[doc_id for doc_id, _ in self.rows])
            temporary.replace(self.path)
        finally:
            temporary.unlink(missing_ok=True)
        return self.vectors

    def search(self, query, language, crop=None, topic=None, *, limit=3):
        query = search_text(query)
        if not query:
            return []
        vectors = self.precompute()
        vector = self.embedder.encode([query])[0]
        scores = vectors @ vector
        ranks = sorted(zip(self.rows, scores), key=lambda item: float(item[1]), reverse=True)
        results = []
        seen = set()
        for (doc_id, _), score in ranks:
            doc = self.documents[doc_id]
            if doc.entry_id in seen or (topic and doc.topic != topic):
                continue
            if crop and "*" not in doc.crop and crop not in doc.crop:
                continue
            if crop is None and doc.entry_id == "leaf-spots":
                continue
            seen.add(doc.entry_id)
            results.append(Match(self.documents[f"{doc.entry_id}.{language}"], float(score)))
            if len(results) >= limit:
                break
        return results
