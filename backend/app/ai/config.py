import os
from dataclasses import dataclass
from pathlib import Path

WHISPER_BASE = ("Systran/faster-whisper-base", "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66")
WHISPER_TINY = ("Systran/faster-whisper-tiny", "d90ca5fe260221311c53c58e660288d3deb8d356")
MINILM = ("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", "e8f8c211226b894fcb81acc59f3b34ba3efd5f42")
QWEN = ("Qwen/Qwen2.5-0.5B-Instruct-GGUF", "9217f5db79a29953eb74d5343926648285ec7e67")
QWEN_FILE = "qwen2.5-0.5b-instruct-q4_k_m.gguf"
MAX_AUDIO_BYTES = 8 * 1024 * 1024
MAX_AUDIO_SECONDS = 28


@dataclass(frozen=True)
class Settings:
    cache: Path
    whisper: str = "base"
    threads: int = 2
    timeout: int = 240
    llama_timeout: int = 60
    context_length: int = 1536
    llama_server: str = "llama-server"
    minilm_file: str = "model_quint8_avx2.onnx"
    offline: bool = False

    @classmethod
    def from_env(cls):
        whisper = os.getenv("KISAN_WHISPER", "base")
        if whisper not in {"base", "tiny"}:
            raise ValueError("KISAN_WHISPER must be base or tiny")
        return cls(
            cache=Path(os.getenv("KISAN_MODEL_CACHE", ".models")).resolve(),
            whisper=whisper,
            threads=max(1, int(os.getenv("KISAN_AI_THREADS", "2"))),
            timeout=max(5, int(os.getenv("KISAN_AI_TIMEOUT", "240"))),
            llama_timeout=max(5, int(os.getenv("KISAN_LLAMA_TIMEOUT", "60"))),
            context_length=min(2048, max(1024, int(os.getenv("KISAN_LLM_CONTEXT", "1536")))),
            llama_server=os.getenv("KISAN_LLAMA_SERVER", "llama-server"),
            minilm_file=os.getenv("KISAN_MINILM_FILE", "model_quint8_avx2.onnx"),
            offline=os.getenv("KISAN_MODELS_OFFLINE", "0") == "1",
        )


class AIError(Exception):
    def __init__(self, code: str, status: int = 503):
        super().__init__(code)
        self.code = code
        self.status = status


def model_file(settings: Settings, model: tuple[str, str], filename: str) -> str:
    from huggingface_hub import hf_hub_download

    return hf_hub_download(repo_id=model[0], revision=model[1], filename=filename,
                           cache_dir=settings.cache / "hub", local_files_only=settings.offline,
                           etag_timeout=15)


def whisper_directory(settings: Settings) -> str:
    repo = WHISPER_TINY if settings.whisper == "tiny" else WHISPER_BASE
    files = ("config.json", "model.bin", "tokenizer.json", "vocabulary.txt")
    return str(Path([model_file(settings, repo, file) for file in files][0]).parent)
