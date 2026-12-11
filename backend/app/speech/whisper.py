from .audio import SAMPLE_RATE, Transcription, decode_audio
from ..config import Settings, whisper_directory

MAX_COMPRESSION_RATIO = 2.4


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
        segments, _ = model.transcribe(audio, language=language, beam_size=1, vad_filter=True,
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
                             needs_clarification=len(parts) != len(decoded) or not transcript
                             or detected != language or probability < 0.65
                             or (mean_logp is not None and mean_logp < -0.8),
                             speech_provider=model_name)
