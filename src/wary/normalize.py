"""Text normalization shared by training and inference.

IMPORTANT: web/wary.js re-implements this file line for line. Any change here
must be mirrored there, or tests/test_js_parity.py will fail.

Normalization turns the parts of a message that vary endlessly (links, phone
numbers, amounts, codes) into a few stable tokens, so the model learns
"this message contains a shortened link and a money amount" instead of
memorising one scammer's domain.
"""
from __future__ import annotations

import re
import unicodedata

SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rb.gy", "ow.ly",
    "shorturl.at", "tiny.cc", "t.ly", "s.id", "rebrand.ly", "bl.ink", "short.io",
    "buff.ly", "v.gd", "lnkd.in", "qrco.de",
}
ODD_TLDS = {
    "top", "xyz", "info", "click", "live", "icu", "buzz", "shop", "online", "site",
    "cc", "ru", "cn", "tk", "ml", "ga", "cf", "gq", "vip", "work", "loan", "life",
    "link", "win", "bid", "rest", "cyou", "sbs", "cfd", "monster", "support", "help",
}

# Bare domains ("evri-fee.top/x") only count as links with a known TLD, so that
# chat like "ok.see you" is not mistaken for a URL.
KNOWN_TLDS = ODD_TLDS | {
    "com", "net", "org", "co", "uk", "us", "ca", "au", "nz", "in", "io", "me", "ly",
    "gl", "gd", "de", "fr", "es", "it", "nl", "be", "ch", "se", "no", "ie", "sg", "my",
    "ph", "za", "ng", "ke", "pk", "gov", "edu", "biz", "app", "dev", "ai", "tv", "to",
    "at", "id", "ws", "mobi", "pro", "store", "page", "lt", "cn", "ru",
}

# Python's \s, \b and \d are Unicode-aware but JavaScript's are ASCII-only, so
# every regex uses re.ASCII and whitespace is spelled out explicitly. Both
# languages then agree exactly.
WS = "\\t\\n\\r\\f\\v \\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff"
A = re.ASCII

# Order matters: emails, then URLs, money, phones, codes, other numbers.
URL_RE = re.compile(
    r"(?:https?://|www\.)[^" + WS + r"<>\"]+"
    r"|\b[a-z0-9][a-z0-9-]*(?:\.[a-z0-9-]+)*\.[a-z]{2,10}(?:/[^" + WS + r"<>\"]*)?",
    A,
)
EMAIL_RE = re.compile(r"\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b", A)
MONEY_RE = re.compile(
    r"(?:[$£€₹¥₦]|\b(?:usd|gbp|eur|inr|rs\.?|aud|cad|ngn|a\$|c\$))[ \t]?\d[\d,]*(?:\.\d+)?k?"
    r"|\b\d[\d,]*(?:\.\d+)?[ \t]?(?:dollars|pounds|euros|rupees|usd|gbp|eur|inr|bucks)\b",
    A,
)
PHONE_RE = re.compile(r"\+?\d[\d \t().-]{6,}\d", A)
CODE_RE = re.compile(r"\b\d{4,8}\b", A)
NUM_RE = re.compile(r"\b\d+\b", A)  # standalone only: keeps "amaz0n" intact
SPACE_RE = re.compile("[" + WS + "]+")
HOST_RE = re.compile(r"^(?:https?://)?([^/?#:]+)")
IP_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$", A)
ALPHA_RE = re.compile(r"^[a-z]+$")
DIGITS_RE = re.compile(r"^[0-9]+$")
TRAIL_RE = re.compile(r"[.,!?;:)]+$")
FILE_EXT_RE = re.compile(r"\.(?:jpg|jpeg|png|gif|pdf|doc|docx|txt|mp3|mp4)$")


def _url_token(match: re.Match) -> str:
    url = TRAIL_RE.sub("", match.group(0))
    host_m = HOST_RE.match(url)
    host = host_m.group(1) if host_m else url
    host = host.removeprefix("www.")
    if FILE_EXT_RE.search(host):  # "photo.jpg" is not a link
        return match.group(0)
    parts = host.split(".")
    tld = parts[-1]
    if not IP_RE.match(host) and (len(parts) < 2 or not ALPHA_RE.match(tld)):
        return match.group(0)
    explicit = url.startswith(("http://", "https://", "www."))
    if not explicit and tld not in KNOWN_TLDS:
        return match.group(0)
    out = ["<url>"]
    if host in SHORTENERS:
        out.append("<short_url>")
    if IP_RE.match(host):
        out.append("<ip_url>")
    elif tld in ODD_TLDS:
        out.append("<odd_tld>")
    if not IP_RE.match(host) and (host.count("-") >= 2 or len(parts) >= 4):
        out.append("<long_url>")
    # keep the words inside the domain: "usps-redelivery" says a lot
    words = [w for p in parts[:-1] for w in p.split("-") if w and not DIGITS_RE.match(w)]
    out.extend(words[:4])
    return " " + " ".join(out) + " "


def normalize(text: str) -> str:
    """Return the canonical lower-case form of a message."""
    t = unicodedata.normalize("NFKC", text).lower()
    t = t.replace("\ufffd", " ")
    t = EMAIL_RE.sub(" <email> ", t)
    t = URL_RE.sub(_url_token, t)
    t = MONEY_RE.sub(" <money> ", t)
    t = PHONE_RE.sub(" <phone> ", t)
    t = CODE_RE.sub(" <code> ", t)
    t = NUM_RE.sub(" <num> ", t)
    return SPACE_RE.sub(" ", t).strip()
