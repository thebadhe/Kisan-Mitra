import json
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel

from .intent_engine import matches
from ..api.models import Intent, Language, Source


class Entry(BaseModel):
    id: str
    crop: list[str]
    intent: Intent
    symptoms: list[str]
    keywords: dict[str, list[str]]
    semantic_examples: dict[Language, list[str]]
    clarification: dict[Language, str] | None
    actions: dict[Language, str]
    escalation: dict[Language, str]
    source: Source | None
    verification: Literal["demo_requires_expert_review"]


class KnowledgeRetriever(Protocol):
    def retrieve(self, tokens: list[str], language: Language, crop: str | None) -> Entry | None: ...
    def get(self, entry_id: str) -> Entry: ...


class LocalKnowledge:
    def __init__(self):
        path = Path(__file__).parent / "knowledge" / "entries.json"
        self.entries = {}
        for raw in json.loads(path.read_text(encoding="utf-8")):
            entry = Entry.model_validate(raw)
            if entry.id in self.entries:
                raise ValueError(f"Duplicate knowledge ID {entry.id}")
            self.entries[entry.id] = entry
        if not self.entries:
            raise ValueError("The knowledge base is empty")

    def get(self, entry_id: str) -> Entry:
        return self.entries[entry_id]

    def retrieve(self, tokens: list[str], language: Language, crop: str | None) -> Entry | None:
        best = None
        best_score = 0
        for entry in self.entries.values():
            if "*" not in entry.crop and crop not in entry.crop:
                if crop is not None or entry.id != "leaf-changes":
                    continue
            terms = {term for terms in entry.keywords.values() for term in terms}
            hits = [term for term in terms if matches(tokens, term)]
            if not hits:
                continue
            specificity = max(len(term.split()) for term in hits)
            localized = int(any(term in entry.keywords[language] for term in hits))
            score = 4 * specificity + min(len(hits), 3) + localized + int(crop in entry.crop)
            if score > best_score:
                best, best_score = entry, score
        return best
