"""wary-small tests. Skipped unless the runtime and a local export exist
(`pip install "wary[small]"`, then `make train-small export-small`)."""
from pathlib import Path

import pytest

pytest.importorskip("onnxruntime")
pytest.importorskip("tokenizers")

ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / "artifacts" / "wary-small"
pytestmark = pytest.mark.skipif(not (LOCAL / "onnx" / "model_quantized.onnx").exists(),
                                reason="no local wary-small export")


@pytest.fixture(scope="module")
def small():
    from wary.small import WarySmall
    return WarySmall(LOCAL)


def test_probs_and_labels(small):
    p = small.predict_proba("see you at lunch tomorrow")
    assert set(p) == {"safe", "spam", "scam"}
    assert abs(sum(p.values()) - 1) < 1e-4


def test_obvious_cases(small):
    assert small.predict("USPS: package on hold, pay $1.99 at usps-redelivery-help.top").label in (
        "scam", "suspicious")
    assert small.predict("Running 10 mins late, order me a coffee?").label == "safe"


def test_batch_matches_single(small):
    texts = ["hello there", "Your account is locked, verify at secure-bank.click"]
    batch = small.predict_proba_batch(texts)
    for t, b in zip(texts, batch):
        assert all(abs(b[k] - small.predict_proba(t)[k]) < 1e-4 for k in b)


def test_reasons_and_notes(small):
    res = small.predict("Votre colis est bloqué. Payez 1,99 € ici: colis-frais.top pour éviter le retour")
    assert any("English" in n for n in res.notes)
