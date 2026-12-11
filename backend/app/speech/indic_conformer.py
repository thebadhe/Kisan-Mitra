from .audio import SAMPLE_RATE, Transcription, decode_audio
from ..config import Settings, model_file

INDIC_MODEL = ("parismitaglobalsolutions/indicconformer-sherpa-onnx",
               "9721eb71eea141fae0982cfcdb9dd2e3d4953c4a")
INDIC_LANGUAGES = ("mr", "hi")


def indic_files(settings: Settings, language: str) -> tuple[str, str]:
    if language not in INDIC_LANGUAGES:
        raise ValueError("Indic Conformer language must be mr or hi")
    return (model_file(settings, INDIC_MODEL, f"{language}/model.int8.onnx"),
            model_file(settings, INDIC_MODEL, "tokens.txt"))


class IndicTranscriber:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.language = None
        self.recognizer = None

    def preload(self, language: str):
        if self.language != language:
            from sherpa_onnx import OfflineRecognizer

            model, tokens = indic_files(self.settings, language)
            self.recognizer = None
            self.language = None
            self.recognizer = OfflineRecognizer.from_nemo_ctc(
                model=model, tokens=tokens, num_threads=self.settings.threads, provider="cpu",
            )
            self.language = language
        return self.recognizer

    def transcribe(self, data: bytes, language: str) -> Transcription:
        audio = decode_audio(data)
        recognizer = self.preload(language)
        stream = recognizer.create_stream()
        stream.accept_waveform(SAMPLE_RATE, audio)
        recognizer.decode_stream(stream)
        return Transcription(
            transcript=stream.result.text.strip()[:600], detected_language=None,
            transcription_language=language, language_probability=None, mean_log_probability=None,
            duration_seconds=round(len(audio) / SAMPLE_RATE, 2),
            # The CTC decoder does not report a calibrated confidence score.
            needs_clarification=True, speech_provider="indic-conformer",
        )
