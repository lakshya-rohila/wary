"""Turn model features into human-readable reasons."""
from __future__ import annotations

PLACEHOLDERS = {
    "<short_url>": "a shortened link (hides where it really goes)",
    "<odd_tld>": "a link with an unusual domain ending (.top, .xyz, .click…)",
    "<ip_url>": "a link to a raw IP address instead of a website name",
    "<long_url>": "a long, hyphenated lookalike link",
    "<url>": "a link",
    "<money>": "a money amount",
    "<phone>": "a phone number",
    "<code>": "a numeric code",
    "<email>": "an email address",
    "<num>": "a number",
}


# Common words carry weight in the model but explain nothing to a person.
STOPWORDS = {"a", "an", "the", "is", "are", "was", "were", "be", "been", "am", "i", "you", "your", "yours", "we", "our", "me", "my", "it", "its", "this", "that", "these", "those", "to", "of", "in", "on", "at", "for", "from", "by", "with", "and", "or", "but", "if", "so", "as", "do", "does", "did", "have", "has", "had", "will", "would", "can", "could", "just", "not", "no", "yes", "ok", "u", "ur", "hi", "hey", "hello", "pls", "please", "there", "here", "he", "she", "they", "them", "his", "her", "their", "what", "when", "where", "who", "how", "all", "any", "some"}

SHORT = {
    "<short_url>": "[short link]", "<odd_tld>": "[odd link]", "<ip_url>": "[IP link]",
    "<long_url>": "[long link]", "<url>": "[link]", "<money>": "[amount]",
    "<phone>": "[phone]", "<code>": "[code]", "<email>": "[email]", "<num>": "[number]",
}


def describe(feature: str) -> str | None:
    """Map a feature string like 'w:verify' to a reason, or None to skip it.

    Only word and word-pair features are shown: character n-grams are what make
    the model robust, but "erif" means nothing to a person.
    """
    kind, _, body = feature.partition(":")
    if kind == "w":
        if body in STOPWORDS:
            return None
        return PLACEHOLDERS.get(body, f'the word "{body}"')
    if kind == "b":
        words = body.split(" ")
        if all(w in SHORT or w in STOPWORDS for w in words):
            return None  # two placeholders in a row say nothing new
        return 'the phrase "' + " ".join(SHORT.get(w, w) for w in words) + '"'
    return None
