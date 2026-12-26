"""wary-small: the transformer model (int8 ONNX), optionally combined with wary-tiny.

    pip install "wary[small]"

    from wary.small import WarySmall
    m = WarySmall()                    # downloads lakshyaaaa/wary-small once, then cached
    m.predict("Hi Mum, new number, can you send £200?").label

Predictions come from the transformer alone, which scored best on both test
sets (see reports/metrics.md). wary-tiny is loaded too, only to explain the
verdict in plain words, since its features are readable. combine=True averages
both models' probabilities instead (its own calibrated threshold).
"""
from __future__ import annotations

import json
from pathlib import Path

from .model import MAX_CHARS, Result, Wary, input_notes, verdict
from .normalize import normalize

HF_REPO = "lakshyaaaa/wary-small"


def _require():
    try:
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
    except ImportError as e:  # pragma: no cover
        raise ImportError('wary-small needs extra packages: pip install "wary[small]"') from e
    return np, ort, Tokenizer


class WarySmall:
    def __init__(self, path: str | Path | None = None, combine: bool = False,
                 quantized: bool = True):
        np, ort, Tokenizer = _require()
        self._np = np
        root = Path(path) if path else self._download()
        meta = json.loads((root / "wary.json").read_text())
        self.labels: list[str] = meta["labels"]
        self.max_length: int = meta["max_length"]
        self.tok = Tokenizer.from_file(str(root / "tokenizer.json"))
        self.tok.enable_truncation(self.max_length)
        self.tok.enable_padding(pad_id=0, pad_token="[PAD]")
        onnx = root / "onnx" / ("model_quantized.onnx" if quantized else "model.onnx")
        self.session = ort.InferenceSession(str(onnx), providers=["CPUExecutionProvider"])
        self.combine = combine
        self.tiny = Wary()  # explanations (and the ensemble, if combine=True)
        th = meta["thresholds"]
        key = "scam_ensemble" if combine and "scam_ensemble" in th else "scam"
        self.thresholds = {"scam": th[key]}

    @staticmethod
    def _download() -> Path:
        from huggingface_hub import snapshot_download
        root = Path(snapshot_download(HF_REPO, allow_patterns=[
            "wary.json", "tokenizer.json", "onnx/model_quantized.onnx"]))
        if not (root / "wary.json").exists():
            raise FileNotFoundError(
                f"Couldn't download wary-small from huggingface.co/{HF_REPO}. Check your "
                "internet connection, or pass a local folder: WarySmall('path/to/wary-small').")
        return root

    def _small_probs(self, texts: list[str]):
        np = self._np
        encs = self.tok.encode_batch([normalize(t[:MAX_CHARS]) for t in texts])
        feed = {
            "input_ids": np.array([e.ids for e in encs], dtype=np.int64),
            "attention_mask": np.array([e.attention_mask for e in encs], dtype=np.int64),
            "token_type_ids": np.array([e.type_ids for e in encs], dtype=np.int64),
        }
        logits = self.session.run(["logits"], feed)[0]
        e = np.exp(logits - logits.max(axis=1, keepdims=True))
        return e / e.sum(axis=1, keepdims=True)

    def predict_proba_batch(self, texts: list[str], batch_size: int = 64) -> list[dict[str, float]]:
        out = []
        for i in range(0, len(texts), batch_size):
            chunk = texts[i : i + batch_size]
            ps = self._small_probs(chunk)
            for text, p in zip(chunk, ps):
                probs = {lab: float(p[k]) for k, lab in enumerate(self.labels)}
                if self.combine:
                    t = self.tiny.predict_proba(text)
                    probs = {lab: (probs[lab] + t[lab]) / 2 for lab in self.labels}
                out.append({k: round(v, 6) for k, v in probs.items()})
        return out

    def predict_proba(self, text: str) -> dict[str, float]:
        return self.predict_proba_batch([text])[0]

    def predict(self, text: str, explain: int = 3) -> Result:
        probs = self.predict_proba(text)
        label = verdict(probs, self.thresholds)
        reasons: list[str] = []
        if explain:
            _, vec, feats = self.tiny.scores(text)
            reasons = self.tiny._reasons(label, vec, feats, explain)
        return Result(label=label, probs=probs, reasons=reasons, notes=input_notes(text))
