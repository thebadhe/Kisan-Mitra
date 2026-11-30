import argparse
from time import perf_counter

from ..knowledge_service import LocalKnowledge
from .config import MINILM, QWEN, QWEN_FILE, Settings, model_file, whisper_directory
from .embeddings import MiniLM
from .indic_conformer import INDIC_LANGUAGES, indic_files
from .retriever import VectorIndex


def main():
    parser = argparse.ArgumentParser(description="Cache optional CPU models and precompute Kisan Mitra embeddings")
    parser.add_argument("part", choices=("all", "indic-mr", "indic-hi", "whisper", "index", "qwen"),
                        default="all", nargs="?")
    args = parser.parse_args()
    settings = Settings.from_env()
    start = perf_counter()
    for language in INDIC_LANGUAGES:
        if args.part in {"all", f"indic-{language}"}:
            print(f"Indic Conformer ({language}):", indic_files(settings, language)[0], flush=True)
    if args.part in {"all", "whisper"}:
        print("Whisper:", whisper_directory(settings), flush=True)
    if args.part in {"all", "index"}:
        index = VectorIndex(LocalKnowledge(), MiniLM(settings), settings.cache, f"{MINILM[1]}:{settings.minilm_file}")
        vectors = index.precompute()
        print("MiniLM index:", index.path, vectors.shape, flush=True)
    if args.part in {"all", "qwen"}:
        print("Qwen:", model_file(settings, QWEN, QWEN_FILE), flush=True)
    print(f"Completed in {perf_counter() - start:.1f}s")


if __name__ == "__main__":
    main()
