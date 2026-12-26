"""Python and web/wary.js must agree exactly, or the demo lies.

Runs 200+ real and synthetic messages plus nasty edge cases through both and
compares normalized text, feature hashes, raw scores and final labels.
"""
import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from wary.features import feature_strings, fnv1a
from wary.model import Wary
from wary.normalize import normalize

ROOT = Path(__file__).resolve().parent.parent
EDGE_CASES = [
    "",
    "   ",
    "Ｆｕｌｌｗｉｄｔｈ ＰＡＹ ＄５０ now",          # NFKC
    "Emoji 🚨📦 parcel held 💸 pay £1.99",          # astral code points
    "İstanbul ΣΊΣΥΦΟΣ straße café naïve",            # tricky lower-casing
    "call +44 (0)20 7946 0958 or 0800-123-4567",
    "go to www.secure-login.example-bank.co.uk/verify?id=1",
    "http://203.0.113.7/login.php",
    "ok.see you at 5pm, room 12",
    "photo.jpg attached, invoice.pdf too",
    "Amaz0n: acct l0cked. v3rify at amzn-help.click",
    "tab\tnew\nline\u00a0nbsp\u2009thin\u3000ideo",
    "rs.500 cashback, USD 20, 15 dollars, ₹1,500.00",
    "\ufffd broken encoding \ufffd",
    "pay now at evri-fee.top " * 400,          # longer than MAX_CHARS: cut identically
    "🚨" * 6000,                                # astral chars past the cut point
]


def messages():
    rng = random.Random(0)
    rows = []
    for name in ("test", "modern_eval"):
        p = ROOT / "data" / "processed" / f"{name}.jsonl"
        if p.exists():
            rows += [json.loads(l)["text"] for l in p.read_text("utf-8").splitlines() if l]
    rng.shuffle(rows)
    return EDGE_CASES + rows[:200]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_python_and_js_agree():
    texts = messages()
    out = subprocess.run(["node", str(ROOT / "tests" / "js_runner.js")], input=json.dumps(texts),
                         capture_output=True, text=True, check=True)
    js = json.loads(out.stdout)
    model = Wary()
    for text, j in zip(texts, js):
        norm = normalize(text)
        assert j["norm"] == norm, f"normalize differs for {text!r}"
        assert j["hashes"] == [fnv1a(f) for f in feature_strings(norm)[:50]], text
        z, _, _ = model.scores(text)
        assert all(abs(a - b) < 1e-9 for a, b in zip(z, j["z"])), f"scores differ for {text!r}"
        assert j["label"] == model.predict(text).label, text
