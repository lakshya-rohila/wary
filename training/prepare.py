"""Build data/processed/{train,val,test,modern_eval}.jsonl.

Rules (see docs/LABELING.md and DATASET_CARD.md):
  * labels: safe / spam / scam
  * Mendeley SMS Phishing labels are used as-is (ham->safe, spam->spam, smishing->scam)
  * UCI spam is split into spam vs scam: if the same message is in Mendeley we
    take Mendeley's label, otherwise keyword rules decide and the message is
    written to reports/relabel_review.csv for a human to check
  * exact duplicates (after normalization) are removed across ALL splits
  * test is REAL data only; synthetic data never enters test
  * synthetic seed data: ~25% of template groups per category are held out as
    modern_eval, so we measure generalisation to unseen scam *styles*
"""
from __future__ import annotations

import csv
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from wary.normalize import normalize

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
SYNTH = ROOT / "training" / "synth"
COMMUNITY = ROOT / "data" / "community"
REPORTS = ROOT / "reports"
SEED = 42
LABELS = ("safe", "spam", "scam")

# A UCI "spam" message is a scam if it tries to extract money or data:
# prizes you must call a premium number to claim, fake account alerts, etc.
SCAM_RULE = re.compile(
    r"\b(won|winner|win|prize|claim|award(ed)?|selected|guaranteed|urgent|"
    r"cash|bonus|account|verify|security|password|bank|unredeemed|"
    r"customer service|congrat\w*|reward|voucher|holiday|lucky)\b",
    re.IGNORECASE,
)


# CONTRIBUTING.md asks people to redact with [PHONE], [LINK] etc. Swap those for
# fake values that normalize to the same tokens the model sees in real messages.
REDACTIONS = {
    "[PHONE]": "+1 202 555 0143", "[EMAIL]": "name@example.com", "[ACCOUNT]": "XX1234",
    "[CODE]": "482913", "[REF]": "REF839201", "[NAME]": "Alex", "[ADDRESS]": "12 High Street",
    "[LINK]": " <url> ",
}


def unredact(text: str) -> str:
    for k, v in REDACTIONS.items():
        text = re.sub(re.escape(k), v, text, flags=re.IGNORECASE)
    return text


def row(text, label, source, category="", group=""):
    return {"text": text.strip(), "label": label, "source": source,
            "category": category, "group": group}


def load_mendeley() -> list[dict]:
    path = RAW / "mendeley_smishing" / "Dataset_5971.csv"
    mapping = {"ham": "safe", "spam": "spam", "smishing": "scam"}
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        return [row(r["TEXT"], mapping[r["LABEL"].strip().lower()], "mendeley")
                for r in csv.DictReader(f) if r["TEXT"].strip()]


def load_uci(mendeley_labels: dict[str, str]) -> tuple[list[dict], list[dict]]:
    rows, review = [], []
    for line in (RAW / "uci_sms_spam" / "SMSSpamCollection").read_text("utf-8", "replace").splitlines():
        lab, _, text = line.partition("\t")
        if not text.strip():
            continue
        if lab == "ham":
            rows.append(row(text, "safe", "uci"))
            continue
        known = mendeley_labels.get(normalize(text))
        if known:
            rows.append(row(text, known, "uci"))
        else:
            label = "scam" if SCAM_RULE.search(text) else "spam"
            rows.append(row(text, label, "uci_rule"))
            review.append({"text": text, "rule_label": label})
    return rows, review


def load_jsonl(path: Path) -> list[dict]:
    out = []
    for i, line in enumerate(path.read_text("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("label") not in LABELS:
            sys.exit(f"{path}:{i}: bad label {r.get('label')!r}")
        out.append(row(r["text"], r["label"], r.get("source", path.stem),
                       r.get("category", ""), r.get("group", "")))
    return out


def dedupe(rows: list[dict], seen: set[str]) -> list[dict]:
    """Drop rows whose normalized text is already in `seen` (first wins)."""
    out = []
    for r in rows:
        key = normalize(r["text"])
        if key and key not in seen:
            seen.add(key)
            out.append(r)
    return out


def stratified_split(rows, fracs=(0.8, 0.1, 0.1)):
    rng = random.Random(SEED)
    by_label = defaultdict(list)
    for r in rows:
        by_label[r["label"]].append(r)
    splits = ([], [], [])
    for items in by_label.values():
        rng.shuffle(items)
        a = int(len(items) * fracs[0])
        b = a + int(len(items) * fracs[1])
        splits[0].extend(items[:a])
        splits[1].extend(items[a:b])
        splits[2].extend(items[b:])
    for s in splits:
        rng.shuffle(s)
    return splits


def split_synthetic(rows):
    """Hold out ~25% of template groups per category (at least one)."""
    rng = random.Random(SEED)
    groups = defaultdict(set)
    for r in rows:
        groups[r["category"]].add(r["group"])
    held = set()
    for cat, gs in sorted(groups.items()):
        gs = sorted(gs)
        rng.shuffle(gs)
        held.update(gs[: max(1, round(len(gs) * 0.25))])
    train = [r for r in rows if r["group"] not in held]
    evals = [r for r in rows if r["group"] in held]
    return train, evals


def write(name, rows):
    with open(OUT / f"{name}.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(exist_ok=True)

    mendeley = load_mendeley()
    m_labels = {normalize(r["text"]): r["label"] for r in mendeley}
    uci, review = load_uci(m_labels)

    # Real data: Mendeley first so its labels win on duplicates.
    seen: set[str] = set()
    real = dedupe(mendeley + uci, seen)
    train, val, test = stratified_split(real)

    # Synthetic + community data go to train (and modern_eval), never test.
    synth = []
    for p in sorted(SYNTH.glob("*.jsonl")):
        synth += load_jsonl(p)
    synth = dedupe(synth, seen)
    synth_train, modern_eval = split_synthetic(synth)
    community = []
    if COMMUNITY.exists():
        for p in sorted(COMMUNITY.glob("*.jsonl")):
            community += load_jsonl(p)
    for r in community:
        r["text"] = unredact(r["text"])
    community = dedupe(community, seen)
    train += synth_train + community
    random.Random(SEED).shuffle(train)

    for name, rows in [("train", train), ("val", val), ("test", test), ("modern_eval", modern_eval)]:
        write(name, rows)

    with open(REPORTS / "relabel_review.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["rule_label", "text"])
        w.writeheader()
        w.writerows(review)

    stats = {name: dict(Counter(r["label"] for r in rows))
             for name, rows in [("train", train), ("val", val), ("test", test),
                                ("modern_eval", modern_eval)]}
    stats["sources_train"] = dict(Counter(r["source"] for r in train))
    stats["uci_rule_relabeled"] = dict(Counter(r["rule_label"] for r in review))
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
