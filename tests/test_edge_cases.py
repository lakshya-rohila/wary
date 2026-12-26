"""Inputs Wary can't judge well must say so instead of silently guessing."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from wary import check
from wary.model import MAX_CHARS, Wary, input_notes

ROOT = Path(__file__).resolve().parent.parent


def has(notes, word):
    return any(word in n for n in notes)


def test_empty_and_whitespace():
    assert has(input_notes(""), "Empty")
    assert has(input_notes(" \n\t "), "Empty")


@pytest.mark.parametrize("text", [
    "Votre colis est bloqué. Payez 1,99 € ici pour éviter le retour du colis",
    "Su paquete está retenido. Pague la tarifa de envío aquí para recibirlo hoy mismo",
    "आपका पार्सल रुका हुआ है, कृपया शुल्क का भुगतान करें",
    "Ваша посылка задержана, оплатите доставку по ссылке",
])
def test_non_english_flagged(text):
    assert has(input_notes(text), "English")


@pytest.mark.parametrize("text", [
    "Your parcel is held, pay £1.45 at royalmail-fee.top",
    "ok see you there",
    "Oic... Then better quickly go bathe n settle down...",
    "Hey, running 10 mins late, order me a coffee?",
])
def test_english_not_flagged(text):
    assert not has(input_notes(text), "English")


def test_very_long_input_is_cut_and_noted():
    text = "pay now at evri-fee.top " * 1000
    res = check(text)
    assert has(res.notes, "long")
    m = Wary()
    assert m.scores(text)[0] == m.scores(text[:MAX_CHARS])[0]


def test_weird_input_does_not_crash():
    for text in ["🚨" * 100, "\x00\x01\x02", "<script>alert(1)</script>", "a" * 10, "1234567890"]:
        assert check(text).label in ("safe", "spam", "suspicious", "scam")


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_npm_entry_point():
    js = ("const w=require('./web'); const r=w.check('Your parcel is held, pay £1.45 at "
          "royalmail-fee.top'); console.log(JSON.stringify(r))")
    out = subprocess.run(["node", "-e", js], cwd=ROOT, capture_output=True, text=True, check=True)
    res = json.loads(out.stdout)
    assert res["label"] == check("Your parcel is held, pay £1.45 at royalmail-fee.top").label
