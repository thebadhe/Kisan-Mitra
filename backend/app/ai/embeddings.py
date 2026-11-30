from typing import Protocol

from .config import MINILM, Settings, model_file

DIMENSIONS = 384


class Embedder(Protocol):
    def encode(self, texts: list[str]): ...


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
