"""Prune + quantize artifacts/model.npz into the shipped wary-tiny.json.gz.

  1. Prune: keep the KEEP buckets with the largest weight magnitude. Most of the
     262k hash buckets are never or rarely seen and carry ~0 weight.
  2. Quantize: int8 per class (w ≈ q * scale), a 4x saving over float32.
  3. Calibrate the thresholds on validation data using the *quantized* model,
     the exact one users run:
       scam        lowest p(scam) at which <= 1% of real safe messages are flagged
       suspicious  same idea at <= 3% (a softer "be careful" warning)
  4. Write src/wary/weights/wary-tiny.json.gz and web/model.js (embedded copy).
"""
from __future__ import annotations

import base64
import gzip
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
from sklearn.metrics import f1_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from wary import __version__
from wary.features import DIM
from wary.model import Wary

LABELS = ["safe", "spam", "scam"]
KEEP = 60_000
SCAM_FPR, SUSPICIOUS_FPR = 0.01, 0.03
OUT = ROOT / "src" / "wary" / "weights" / "wary-tiny.json.gz"


def build(W: np.ndarray, b: np.ndarray, keep: int, thresholds: dict) -> dict:
    mag = np.abs(W).max(axis=0)
    idx = np.sort(np.argsort(-mag)[:keep])
    idx = idx[mag[idx] > 0]
    Wk = W[:, idx]
    scale = np.abs(Wk).max(axis=1) / 127.0
    q = np.clip(np.round(Wk / scale[:, None]), -127, 127).astype(int)
    return {
        "name": "wary-tiny",
        "version": __version__,
        "created": date.today().isoformat(),
        "dim": DIM,
        "labels": LABELS,
        "bias": [round(float(x), 6) for x in b],
        "scale": [float(f"{s:.8g}") for s in scale],
        "thresholds": thresholds,
        "idx": np.diff(idx, prepend=0).tolist(),  # delta-encoded
        "w": q.T.reshape(-1).tolist(),            # [bucket0: safe,spam,scam, bucket1: ...]
    }


def save(model: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(model, separators=(",", ":")).encode()
    with gzip.GzipFile(path, "wb", mtime=0) as f:  # mtime=0: reproducible bytes
        f.write(raw)


def threshold_at_fpr(safe_p_scam: list[float], fpr: float) -> float:
    """Lowest threshold t with share(safe p_scam >= t) <= fpr."""
    s = sorted(safe_p_scam, reverse=True)
    allowed = int(len(s) * fpr)
    return round(min(0.99, s[allowed] + 1e-6), 6) if allowed < len(s) else 0.5


def main():
    art = np.load(ROOT / "artifacts" / "model.npz")
    W, b = art["W"], art["b"]
    val = [json.loads(l) for l in (ROOT / "data/processed/val.jsonl").read_text().splitlines() if l]
    y = [LABELS.index(r["label"]) for r in val]

    tmp = ROOT / "artifacts" / "tmp.json.gz"
    save(build(W, b, KEEP, {"scam": 0.5, "suspicious": 0.5}), tmp)
    m = Wary(tmp)
    probs = [m.predict_proba(r["text"]) for r in val]
    pred = [LABELS.index(max(p, key=p.get)) for p in probs]
    safe_p = [p["scam"] for p, r in zip(probs, val) if r["label"] == "safe"]
    th = {"scam": threshold_at_fpr(safe_p, SCAM_FPR),
          "suspicious": threshold_at_fpr(safe_p, SUSPICIOUS_FPR)}
    th["suspicious"] = min(th["suspicious"], th["scam"])

    model = build(W, b, KEEP, th)
    save(model, OUT)
    # Embedded copy so web/index.html also works when opened straight from disk
    # (browsers block fetch() on file://) and stays 100% offline.
    b64 = base64.b64encode(OUT.read_bytes()).decode()
    (ROOT / "web" / "model.js").write_text(f'window.WARY_MODEL_B64 = "{b64}";\n')
    tmp.unlink()
    print(f"kept {len(model['idx'])} buckets, {OUT.stat().st_size / 1024:.0f} KB gzipped")
    print(f"quantized val macro-F1 (argmax): {f1_score(y, pred, average='macro'):.4f}")
    print(f"thresholds: {th}")
    print(f"wrote {OUT.relative_to(ROOT)} and web/model.js")


if __name__ == "__main__":
    main()
