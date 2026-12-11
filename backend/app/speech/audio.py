from dataclasses import dataclass
from io import BytesIO
from typing import Protocol

from ..config import AIError, MAX_AUDIO_SECONDS

SUPPORTED_AUDIO = frozenset({
    "audio/webm", "audio/ogg", "audio/mp4", "audio/wav", "audio/x-wav", "audio/wave",
    "audio/mpeg", "audio/x-m4a", "audio/aac",
})
SAMPLE_RATE = 16_000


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
