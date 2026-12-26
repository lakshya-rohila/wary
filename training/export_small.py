"""Export wary-small to ONNX (fp32 + int8) and calibrate its thresholds.

Layout follows the Hugging Face / transformers.js convention, so the folder can
be uploaded as-is and loaded by transformers, transformers.js, onnxruntime
(any language) and the `wary` Python package:

  artifacts/wary-small/
    config.json  model.safetensors  tokenizer.json  tokenizer_config.json ...
    onnx/model.onnx             fp32
    onnx/model_quantized.onnx   int8 (dynamic quantization), the one wary uses
    wary.json                   preprocessing + calibrated thresholds
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from transformers import BertForSequenceClassification

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "training"))
from export import threshold_at_fpr
from train_small import MAX_LEN, OUT, build_tokenizer, load

from wary import __version__
from wary.small import WarySmall

LABELS = ["safe", "spam", "scam"]


def main():
    model = BertForSequenceClassification.from_pretrained(OUT).eval()
    tok = build_tokenizer()
    tok.save_pretrained(OUT)  # tokenizer.json for every runtime
    onnx_dir = OUT / "onnx"
    onnx_dir.mkdir(exist_ok=True)
    fp32, int8 = onnx_dir / "model.onnx", onnx_dir / "model_quantized.onnx"

    sample = tok(["example message"], return_tensors="pt", padding="max_length",
                 max_length=16, truncation=True)
    sample["token_type_ids"] = torch.zeros_like(sample["input_ids"])  # single sentence: all 0
    names = ["input_ids", "attention_mask", "token_type_ids"]
    dyn = {n: {0: "batch", 1: "sequence"} for n in names} | {"logits": {0: "batch"}}
    torch.onnx.export(model, tuple(sample[n] for n in names), str(fp32), input_names=names,
                      output_names=["logits"], dynamic_axes=dyn, opset_version=17,
                      dynamo=False)
    quantize_dynamic(str(fp32), str(int8), weight_type=QuantType.QInt8)

    # Calibrate on validation with the quantized model alone (same rule as wary-tiny).
    (OUT / "wary.json").write_text(json.dumps({"version": __version__, "labels": LABELS,
                                               "max_length": MAX_LEN, "thresholds": {"scam": 0.5}}))
    small = WarySmall(OUT)
    val = load("val")
    probs = small.predict_proba_batch([r["text"] for r in val])
    safe_p = [p["scam"] for p, r in zip(probs, val) if r["label"] == "safe"]
    # Separate threshold for the small+tiny ensemble (its probabilities are averaged,
    # so they sit on a different scale than either model alone).
    (OUT / "wary.json").write_text(json.dumps({"version": __version__, "labels": LABELS,
                                               "max_length": MAX_LEN,
                                               "thresholds": {"scam": 0.5, "scam_ensemble": 0.5}}))
    ens = WarySmall(OUT, combine=True).predict_proba_batch([r["text"] for r in val])
    ens_safe = [p["scam"] for p, r in zip(ens, val) if r["label"] == "safe"]
    th = {"scam": threshold_at_fpr(safe_p, 0.01), "scam_ensemble": threshold_at_fpr(ens_safe, 0.01)}
    meta = {
        "name": "wary-small",
        "version": __version__,
        "labels": LABELS,
        "max_length": MAX_LEN,
        "preprocess": "wary.normalize (Python) / WaryJS.normalize (JS) before tokenizing",
        "thresholds": th,
    }
    (OUT / "wary.json").write_text(json.dumps(meta, indent=2))
    acc = np.mean([max(p, key=p.get) == r["label"] for p, r in zip(probs, val)])
    print(f"fp32 {fp32.stat().st_size / 1e6:.1f} MB, int8 {int8.stat().st_size / 1e6:.1f} MB")
    print(f"int8 val accuracy {acc:.4f}, thresholds {th}")


if __name__ == "__main__":
    main()
