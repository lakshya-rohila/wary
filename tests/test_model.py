import gzip
import json
import math

import pytest

from wary import Wary, check
from wary.model import DEFAULT_WEIGHTS


@pytest.fixture(scope="module")
def model():
    return Wary()


def test_weights_are_tiny():
    assert DEFAULT_WEIGHTS.stat().st_size < 1024 * 1024  # promise: under 1 MB


def test_weights_file_is_well_formed():
    with gzip.open(DEFAULT_WEIGHTS, "rt") as f:
        m = json.load(f)
    assert m["labels"] == ["safe", "spam", "scam"]
    assert len(m["w"]) == 3 * len(m["idx"])
    assert all(-127 <= q <= 127 for q in m["w"])
    assert 0 < m["thresholds"]["suspicious"] <= m["thresholds"]["scam"] < 1


def test_probabilities_sum_to_one(model):
    p = model.predict_proba("hello, are we still on for lunch?")
    assert set(p) == {"safe", "spam", "scam"}
    assert math.isclose(sum(p.values()), 1.0, abs_tol=1e-5)


# Smoke tests on obvious cases. If these fail after retraining, look closely.
@pytest.mark.parametrize("text", [
    "USPS: Your package is on hold. Pay $1.99 redelivery fee at https://usps-redelivery-help.top",
    "URGENT: your bank account is suspended. Verify now at secure-bank-verify.click or it will be closed",
    "Congratulations! You have won £5000 cash prize. Call 09061701461 to claim now",
])
def test_obvious_scams(model, text):
    assert model.predict(text).label in ("scam", "suspicious")


@pytest.mark.parametrize("text", [
    "Hey, running 10 mins late, order me a coffee?",
    "Mum said dinner is at 7 tonight, bring the salad",
    "Can you send me the slides from today's meeting?",
])
def test_obvious_safe(model, text):
    assert model.predict(text).label == "safe"


def test_reasons_for_scam(model):
    res = model.predict("Your parcel is on hold, pay $1.99 at evri-fee.top", explain=3)
    assert res.reasons and all(isinstance(r, str) for r in res.reasons)


def test_check_helper():
    assert check("see you tomorrow at the gym").label == "safe"
