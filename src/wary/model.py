"""Load the shipped wary-tiny weights and classify messages.

Pure Python with no dependencies, so it runs anywhere Python runs (servers,
Raspberry Pi, Pyodide in the browser, Termux on Android).
"""
from __future__ import annotations

import gzip
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from .explain import describe
from .features import DIM, fnv1a, vectorize

DEFAULT_WEIGHTS = Path(__file__).parent / "weights" / "wary-tiny.json.gz"
MAX_CHARS = 5000  # Wary is built for short messages; longer input is cut (same in wary.js)


# Very common English words. A message of 8+ words with none of them is almost
# certainly another language (catches French/Spanish/... in Latin script).
ENGLISH_HINTS = frozenset(
    ["the", "to", "and", "a", "of", "you", "your", "is", "in", "it", "for", "on", "are", "this", "that", "be", "at", "with", "have", "me", "my", "we", "i", "will", "can", "please", "now", "from", "by", "not", "if", "or", "our", "call", "get", "just", "pay", "account", "has", "been", "was", "do", "an", "as", "so", "here", "click", "u", "ur", "ok", "k", "im", "then", "go", "hi", "what", "whats", "when", "time", "send", "see", "got", "yes", "no", "all", "up", "out", "about", "like", "know", "he", "she", "they", "them", "amt", "bal", "credit", "debit", "alert"]
)
WORD_SPLIT_RE = re.compile(r"[a-z]+")


def input_notes(text: str) -> list[str]:
    """Warnings about input Wary can't judge well. Mirrored in web/wary.js."""
    notes = []
    if not text.strip():
        return ["Empty message: there is nothing to check."]
    if len(text) > MAX_CHARS:
        notes.append(f"Very long text: Wary is built for short messages, so only the first "
                     f"{MAX_CHARS:,} characters were checked.")
    letters = [c for c in text if c.isalpha()]
    words = WORD_SPLIT_RE.findall(text.lower())
    non_latin = len(letters) >= 10 and sum(not c.isascii() for c in letters) / len(letters) > 0.5
    no_english = len(words) >= 8 and not any(w in ENGLISH_HINTS for w in words)
    if non_latin or no_english:
        notes.append("This doesn't look like English. Wary v0.1 only understands English, "
                     "so this result is not reliable.")
    return notes


@dataclass
class Result:
    label: str                      # final verdict: safe / spam / suspicious / scam
    probs: dict[str, float]         # model probabilities for safe / spam / scam
    reasons: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)  # input warnings (empty, too long, not English)

    @property
    def is_scam(self) -> bool:
        return self.label == "scam"

    def to_dict(self) -> dict:
        return {"label": self.label, "probs": self.probs, "reasons": self.reasons,
                "notes": self.notes}


def verdict(probs: dict[str, float], thresholds: dict[str, float]) -> str:
    """Turn model probabilities into the label a person sees.

    probs       e.g. {"safe": 0.10, "spam": 0.15, "scam": 0.75}
    thresholds  from the weights file, calibrated on validation data:
                  "scam"        p(scam) at which no more than ~1% of real
                                safe messages get flagged as scam
                  "suspicious"  a lower bar for an "unsure, be careful" warning
    returns     "safe", "spam", "suspicious" or "scam"

    Policy ("argmax + suspicious band"), chosen by comparing options on data:
      * say SCAM only when scam is the model's top pick: a hard "scam" on a real
        bank alert is the worst error Wary can make (0.6% of safe test messages);
      * say SUSPICIOUS when p(scam) clears the calibrated threshold but isn't the
        top pick, a gentle "check first" that catches extra scams (test: scams
        warned 76% -> 83%) at the cost of cautioning ~2% of safe messages;
      * otherwise the top pick (safe or spam).
    Keep web/wary.js verdict() identical.
    """
    top = max(probs, key=probs.get)
    if top == "scam":
        return "scam"
    if probs["scam"] >= thresholds["scam"]:
        return "suspicious"
    return top


class Wary:
    """A loaded wary-tiny model.

    >>> from wary import Wary
    >>> Wary().predict("Your parcel is on hold, pay $1.99 at evri-fee.top").label
    'scam'
    """

    def __init__(self, path: str | Path | None = None):
        path = Path(path) if path else DEFAULT_WEIGHTS
        with gzip.open(path, "rt", encoding="utf-8") as f:
            m = json.load(f)
        if m["dim"] != DIM:
            raise ValueError(f"weights dim {m['dim']} != features dim {DIM}")
        self.meta = {k: v for k, v in m.items() if k not in ("idx", "w")}
        self.labels: list[str] = m["labels"]
        self.bias: list[float] = m["bias"]
        self.thresholds: dict[str, float] = m["thresholds"]
        scale, n = m["scale"], len(self.labels)
        self.weights: dict[int, list[float]] = {}
        pos = 0
        for i, delta in enumerate(m["idx"]):
            pos += delta  # indices are delta-encoded to keep the file small
            q = m["w"][i * n : (i + 1) * n]
            self.weights[pos] = [q[k] * scale[k] for k in range(n)]

    def scores(self, text: str) -> tuple[list[float], dict[int, float], list[str]]:
        vec, feats = vectorize(text[:MAX_CHARS])
        z = list(self.bias)
        for k, v in vec.items():
            w = self.weights.get(k)
            if w:
                for c in range(len(z)):
                    z[c] += v * w[c]
        return z, vec, feats

    def predict_proba(self, text: str) -> dict[str, float]:
        z, _, _ = self.scores(text)
        return _softmax(self.labels, z)

    def predict(self, text: str, explain: int = 3) -> Result:
        z, vec, feats = self.scores(text)
        probs = _softmax(self.labels, z)
        label = verdict(probs, self.thresholds)
        reasons = self._reasons(label, vec, feats, explain) if explain else []
        return Result(label=label, probs=probs, reasons=reasons, notes=input_notes(text))

    def _reasons(self, label, vec, feats, top_k) -> list[str]:
        """Word-level features that pushed hardest toward the predicted class."""
        target = "scam" if label == "suspicious" else label
        if target == "safe":
            return []
        t = self.labels.index(target)
        scored: dict[str, float] = {}
        for f in set(feats):
            k = fnv1a(f) % DIM
            w = self.weights.get(k)
            if not w:
                continue
            others = max(w[c] for c in range(len(w)) if c != t)
            contrib = vec[k] * (w[t] - others)
            text = describe(f)
            if text and contrib > 0:
                scored[text] = max(scored.get(text, 0.0), contrib)
        return [r for r, _ in sorted(scored.items(), key=lambda x: -x[1])[:top_k]]


def _softmax(labels: list[str], z: list[float]) -> dict[str, float]:
    m = max(z)
    e = [math.exp(v - m) for v in z]
    s = sum(e)
    return {lab: round(ei / s, 6) for lab, ei in zip(labels, e)}
