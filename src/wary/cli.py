"""wary: check text messages for scams from the terminal.

  wary "Your parcel is on hold, pay $1.99 at evri-fee.top"
  wary --file messages.txt           # one message per line
  echo "msg" | wary                  # read stdin
  wary --json "msg"                  # machine-readable output
"""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .model import Wary

ICONS = {"safe": "✅", "spam": "📢", "suspicious": "⚠️ ", "scam": "🚨"}
ADVICE = {
    "scam": "Don't click links, call numbers or share codes. Contact the company "
            "through its official app or a number you already trust.",
    "suspicious": "Be careful. Verify with the sender through a channel you already trust.",
    "spam": "Probably unwanted marketing. Safe to ignore or block.",
    "safe": "No scam signs found. Still never share passwords or one-time codes.",
}


def render(text: str, res, color: bool) -> str:
    c = {"scam": "31", "suspicious": "33", "spam": "36", "safe": "32"}[res.label]
    head = f"{ICONS[res.label]} {res.label.upper()}"
    if color:
        head = f"\033[1;{c}m{head}\033[0m"
    probs = "  ".join(f"{k} {v:.0%}" for k, v in res.probs.items())
    lines = [f"{head}   ({probs})", f"   {text[:100]}{'…' if len(text) > 100 else ''}"]
    if res.reasons:
        lines.append("   why: " + "; ".join(res.reasons))
    for note in res.notes:
        lines.append("   note: " + note)
    lines.append("   tip: " + ADVICE[res.label])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="wary", description="Tiny on-device scam text detector.")
    ap.add_argument("message", nargs="*", help="message text (or use --file / stdin)")
    ap.add_argument("-f", "--file", help="file with one message per line")
    ap.add_argument("--json", action="store_true", help="output JSON lines")
    ap.add_argument("--small", action="store_true",
                    help='use wary-small, the more accurate transformer (pip install "wary[small]")')
    ap.add_argument("--weights", help="path to a different wary-tiny weights file")
    ap.add_argument("-V", "--version", action="version", version=f"wary {__version__}")
    args = ap.parse_args(argv)

    if args.message:
        messages = [" ".join(args.message)]
    elif args.file:
        with open(args.file, encoding="utf-8") as f:
            messages = [l.strip() for l in f if l.strip()]
    elif not sys.stdin.isatty():
        messages = [l.strip() for l in sys.stdin if l.strip()]
    else:
        ap.print_help()
        return 2

    messages = [m for m in messages if m.strip()]
    if not messages:
        print("Nothing to check: the message is empty.")
        return 0

    if args.small:
        from .small import WarySmall
        model = WarySmall()
    else:
        model = Wary(args.weights)
    color = sys.stdout.isatty()
    worst = 0
    for text in messages:
        res = model.predict(text)
        worst = max(worst, {"safe": 0, "spam": 0, "suspicious": 1, "scam": 2}[res.label])
        if args.json:
            print(json.dumps({"text": text, **res.to_dict()}, ensure_ascii=False))
        else:
            print(render(text, res, color) + "\n")
    return worst  # exit code: 0 ok, 1 suspicious, 2 scam (handy in scripts)


if __name__ == "__main__":
    sys.exit(main())
