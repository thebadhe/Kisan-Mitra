from ..config import AIError
from ..offline.intent_engine import CROP_ALIASES, identified, normalize
from .models import KnowledgeArgs, KnowledgeResults


async def search_knowledge(knowledge, ai, args: KnowledgeArgs) -> KnowledgeResults:
    tokens = normalize(args.query)
    crops = identified(tokens, CROP_ALIASES)
    crop = crops[0] if len(crops) == 1 else None
    entry = knowledge.retrieve(tokens, args.language, crop)
    if not entry:
        if not ai:
            return KnowledgeResults()
        try:
            async with ai.reserve():
                matches = await ai.run(ai.index.search, args.query, args.language, crop)
        except AIError:
            return KnowledgeResults()
        if not matches or matches[0].score < 0.64:
            return KnowledgeResults()
        entry = knowledge.get(matches[0].document.entry_id)
    return KnowledgeResults(passages=[entry.actions[args.language]], sources=[entry.source] if entry.source else [])
