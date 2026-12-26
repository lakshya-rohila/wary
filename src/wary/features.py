"""Hashed n-gram features, shared by training and inference.

IMPORTANT: web/wary.js mirrors this file exactly (tests/test_js_parity.py).

Each message becomes a sparse vector of DIM buckets:
  * character n-grams (2-5) over the normalized text: robust to typos and
    obfuscation such as "fr33" or "PayPaI", and need no tokenizer;
  * word unigrams and bigrams: carry meaning ("verify account", "pay fee").
Feature strings are hashed with 32-bit FNV-1a, which is trivial to reproduce
byte-for-byte in any language, so no vocabulary file has to ship.
"""
from __future__ import annotations

import math
import re

from .normalize import normalize

DIM = 1 << 18  # 262,144 buckets
CHAR_NGRAMS = (2, 3, 4, 5)
WORD_RE = re.compile(r"<[a-z_]+>|[a-z0-9']+", re.ASCII)

_FNV_OFFSET = 0x811C9DC5
_FNV_PRIME = 0x01000193


def fnv1a(s: str) -> int:
    """32-bit FNV-1a over the UTF-8 bytes of s."""
    h = _FNV_OFFSET
    for b in s.encode("utf-8"):
        h ^= b
        h = (h * _FNV_PRIME) & 0xFFFFFFFF
    return h


def feature_strings(norm: str) -> list[str]:
    """All feature strings for an already-normalized message (with repeats)."""
    feats: list[str] = []
    words = WORD_RE.findall(norm)
    feats.extend("w:" + w for w in words)
    feats.extend("b:" + a + " " + b for a, b in zip(words, words[1:]))
    padded = " " + norm + " "
    for n in CHAR_NGRAMS:
        feats.extend("c:" + padded[i : i + n] for i in range(len(padded) - n + 1))
    return feats


def vectorize(text: str) -> tuple[dict[int, float], list[str]]:
    """Return ({bucket: value}, feature_strings) for a raw message.

    Values are sublinear term frequencies (1 + ln count), L2-normalised so long
    and short messages are on the same scale.
    """
    feats = feature_strings(normalize(text))
    counts: dict[int, int] = {}
    for f in feats:
        k = fnv1a(f) % DIM
        counts[k] = counts.get(k, 0) + 1
    vec = {k: 1.0 + math.log(c) for k, c in counts.items()}
    norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
    return {k: v / norm for k, v in vec.items()}, feats
