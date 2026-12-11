import os
from collections import ChainMap
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from dotenv import dotenv_values
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = ".env"


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_file_encoding="utf-8-sig", env_prefix="KISAN_",
        extra="ignore", frozen=True, hide_input_in_errors=True,
    )
    mode: Literal["default", "ai"] = "default"
    db_path: Path = Path(".kisan-data/accounts.sqlite3")
    live_tools: bool = True
    web_search: bool = True
    tts_provider: Literal["auto", "browser", "gtts"] = "gtts"
    secure_cookie: bool = False
    market_key: SecretStr = Field(default=SecretStr(""), validation_alias="DATA_GOV_IN_API_KEY")
    groq_key: SecretStr = Field(default=SecretStr(""), validation_alias="GROQ_API_KEY")
    llm_text_model: str = Field(default="openai/gpt-oss-120b", validation_alias="LLM_TEXT_MODEL")
    llm_vision_model: str = Field(default="qwen/qwen3.8-27b", validation_alias="LLM_VISION_MODEL")
    llm_fallback_provider: str = Field(default="gemini", validation_alias="LLM_FALLBACK_PROVIDER")
    llm_fallback_key: SecretStr = Field(default=SecretStr(""), validation_alias="LLM_FALLBACK_KEY")
    llm_fallback_model: str = Field(default="gemini-flash-latest", validation_alias="LLM_FALLBACK_MODEL")
    gemini_key: SecretStr = Field(default=SecretStr(""), validation_alias="GEMINI_API_KEY")
    search_provider: str = Field(default="tavily", validation_alias="SEARCH_PROVIDER")
    search_api_key: SecretStr = Field(default=SecretStr(""), validation_alias="SEARCH_API_KEY")
    tavily_key: SecretStr = Field(default=SecretStr(""), validation_alias="TAVILY_API_KEY")
    sarvam_key: SecretStr = Field(default=SecretStr(""), validation_alias="SARVAM_API_KEY")
    hf_token: SecretStr = Field(default=SecretStr(""), validation_alias="HF_TOKEN")
    model_cache: Path = Field(default=Path(".models"), validation_alias="KISAN_MODEL_CACHE")
    mandi_max_age_days: int = Field(default=3, validation_alias="MANDI_MAX_AGE_DAYS")
    stt_device: str = Field(default="cpu", validation_alias="STT_DEVICE")
    tts_device: str = Field(default="cpu", validation_alias="TTS_DEVICE")
    tts_first_sentence_timeout: float = Field(default=8.0, validation_alias="TTS_FIRST_SENTENCE_TIMEOUT")
    session_secret: SecretStr = Field(default=SecretStr(""), validation_alias="SESSION_SECRET")
    allowed_origins: str = Field(default="http://localhost:3000", validation_alias="ALLOWED_ORIGINS")
    max_upload_mb: int = Field(default=4, validation_alias="MAX_UPLOAD_MB")

    @property
    def effective_fallback_key(self) -> str:
        return (self.llm_fallback_key.get_secret_value() or self.gemini_key.get_secret_value()).strip()

    @property
    def effective_search_key(self) -> str:
        return (self.search_api_key.get_secret_value() or self.tavily_key.get_secret_value()).strip()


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
        env = ChainMap(os.environ, dotenv_values(ENV_FILE, encoding="utf-8-sig"))
        whisper = env.get("KISAN_WHISPER", "base")
        if whisper not in {"base", "tiny"}:
            raise ValueError("KISAN_WHISPER must be base or tiny")
        return cls(
            cache=Path(env.get("KISAN_MODEL_CACHE", ".models")).resolve(),
            whisper=whisper,
            threads=max(1, int(env.get("KISAN_AI_THREADS", "2"))),
            timeout=max(5, int(env.get("KISAN_AI_TIMEOUT", "240"))),
            llama_timeout=max(5, int(env.get("KISAN_LLAMA_TIMEOUT", "60"))),
            context_length=min(2048, max(1024, int(env.get("KISAN_LLM_CONTEXT", "1536")))),
            llama_server=env.get("KISAN_LLAMA_SERVER", "llama-server"),
            minilm_file=env.get("KISAN_MINILM_FILE", "model_quint8_avx2.onnx"),
            offline=env.get("KISAN_MODELS_OFFLINE", "0") == "1",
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
