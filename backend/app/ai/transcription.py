from dataclasses import dataclass
from io import BytesIO
from typing import Protocol

from .config import AIError, MAX_AUDIO_SECONDS, Settings, whisper_directory

SUPPORTED_AUDIO = frozenset({
    "audio/webm", "audio/ogg", "audio/mp4", "audio/wav", "audio/x-wav", "audio/wave",
    "audio/mpeg", "audio/x-m4a", "audio/aac",
})
SAMPLE_RATE = 16_000
MAX_COMPRESSION_RATIO = 2.4


@dataclass
class Transcription:
    transcript: str
    detected_language: str | None
    transcription_language: str
    language_probability: float | None
    mean_log_probability: float | None
    duration_seconds: float
    needs_clarification: bool
    speech_provider: str


class Transcriber(Protocol):
    def transcribe(self, data: bytes, language: str) -> Transcription: ...


def decode_audio(data: bytes):
    import av
    import numpy as np

    sampler = av.AudioResampler(format="s16", layout="mono", rate=SAMPLE_RATE)
    output = []
    samples = 0
    try:
        with av.open(BytesIO(data), mode="r") as container:
            stream = next(iter(container.streams.audio), None)
            if stream is None:
                raise AIError("invalid_audio", 422)
            if stream.duration is not None and stream.time_base is not None:
                if float(stream.duration * stream.time_base) > MAX_AUDIO_SECONDS:
                    raise AIError("audio_too_long", 413)
            for frame in container.decode(stream):
                frame.pts = None
                for resampled in sampler.resample(frame):
                    samples += resampled.samples
                    if samples > MAX_AUDIO_SECONDS * SAMPLE_RATE:
                        raise AIError("audio_too_long", 413)
                    output.append(resampled.to_ndarray().ravel())
            for resampled in sampler.resample(None):
                samples += resampled.samples
                if samples > MAX_AUDIO_SECONDS * SAMPLE_RATE:
                    raise AIError("audio_too_long", 413)
                output.append(resampled.to_ndarray().ravel())
    except (av.FFmpegError, EOFError, ValueError) as exc:
        raise AIError("invalid_audio", 422) from exc
    if samples < SAMPLE_RATE // 4:
        raise AIError("empty_audio", 422)
    return np.concatenate(output).astype(np.float32) / 32768.0


class WhisperTranscriber:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.model = None

    def preload(self):
        if self.model is None:
            from faster_whisper import WhisperModel

            self.model = WhisperModel(whisper_directory(self.settings), device="cpu", compute_type="int8",
                                      cpu_threads=self.settings.threads, num_workers=1)
        return self.model

    def transcribe(self, data: bytes, language: str) -> Transcription:
        audio = decode_audio(data)
        model = self.preload()
        detected, probability, _ = model.detect_language(audio, vad_filter=True, language_detection_segments=1)
        # The selected language keeps short Marathi and code-switched speech out of the wrong decoder.
        # Three beams reduced repetitions on the Marathi evaluation recordings.
        marathi = language == "mr"
        segments, _ = model.transcribe(audio, language=language, beam_size=3 if marathi else 1, vad_filter=True,
                                       condition_on_previous_text=False, temperature=0.0)
        decoded = list(segments)
        # Whisper can return a high-confidence loop even after exhausting the decoding attempt.
        parts = [part for part in decoded if part.compression_ratio <= MAX_COMPRESSION_RATIO]
        transcript = " ".join(part.text.strip() for part in parts).strip()[:600]
        mean_logp = sum(part.avg_logprob for part in parts) / len(parts) if parts else None
        model_name = f"faster-whisper-{self.settings.whisper}"
        return Transcription(transcript=transcript, detected_language=detected,
                             transcription_language=language, language_probability=round(probability, 3),
                             mean_log_probability=round(mean_logp, 3) if mean_logp is not None else None,
                             duration_seconds=round(len(audio) / SAMPLE_RATE, 2),
                             # Confident Marathi errors were observed, so review every Marathi turn.
                             needs_clarification=marathi or len(parts) != len(decoded) or not transcript
                             or detected != language or probability < 0.65
                             or (mean_logp is not None and mean_logp < -0.8),
                             speech_provider=model_name)
