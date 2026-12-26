"""Wary: a tiny, private, on-device scam text detector.

    from wary import Wary
    result = Wary().predict("USPS: package on hold, pay $1.99 at usps-help.top")
    result.label    # 'scam'
    result.reasons  # ['a link with an unusual domain ending …', …]
"""
from __future__ import annotations

from .model import Result, Wary, verdict
from .normalize import normalize

__all__ = ["Result", "Wary", "normalize", "verdict"]
__version__ = "0.1.0"

_default: Wary | None = None


def check(text: str) -> Result:
    """Classify one message with the bundled model (loaded once, then cached)."""
    global _default
    if _default is None:
        _default = Wary()
    return _default.predict(text)
