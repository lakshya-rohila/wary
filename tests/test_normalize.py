import pytest

from wary.normalize import normalize


@pytest.mark.parametrize("text, must_contain", [
    ("pay at https://usps-redelivery-help.top now", ["<url>", "<odd_tld>", "<long_url>", "usps"]),
    ("tap bit.ly/3xYz", ["<url>", "<short_url>"]),
    ("login http://203.0.113.7/x", ["<url>", "<ip_url>"]),
    ("fee of $1.99 or £20 or ₹1,500", ["<money>"]),
    ("call +1 (415) 555-0132", ["<phone>"]),
    ("your code is 482913", ["<code>"]),
    ("email me at a.b@example.com", ["<email>"]),
])
def test_placeholders(text, must_contain):
    norm = normalize(text)
    for token in must_contain:
        assert token in norm, (text, norm)


@pytest.mark.parametrize("text", ["ok.see you at 5pm", "photo.jpg attached", "e.g. this"])
def test_not_a_link(text):
    assert "<url>" not in normalize(text)


def test_leetspeak_kept_for_char_ngrams():
    assert "amaz0n" in normalize("Amaz0n account locked")


def test_lowercase_nfkc_and_whitespace():
    assert normalize("  ＨＥＬＬＯ\t\n  World ") == "hello world"


def test_empty():
    assert normalize("") == ""
