"""Evaluate the SHIPPED model (src/wary/weights/wary-tiny.json.gz).

Writes reports/metrics.json and reports/metrics.md. Sets:
  test         real messages only (never seen in training)
  modern_eval  synthetic 2023-2026 scam styles + hard negatives from template
               groups held out of training (tests generalisation to new styles)
Small sets give noisy numbers, so recall/FPR come with 95% Wilson intervals.
"""
from __future__ import annotations

import json
import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from wary.model import DEFAULT_WEIGHTS, Wary, verdict

LABELS = ["safe", "spam", "scam"]
VERDICTS = ["safe", "spam", "suspicious", "scam"]


def load(name):
    p = ROOT / "data" / "processed" / f"{name}.jsonl"
    return [json.loads(l) for l in p.read_text("utf-8").splitlines() if l]


def wilson(k: int, n: int, z: float = 1.96) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 4), round(min(1, c + h), 4)]


def rate(k, n):
    return {"value": round(k / n, 4) if n else None, "k": k, "n": n, "ci95": wilson(k, n)}


def f1s(y, p):
    out = {}
    for lab in LABELS:
        tp = sum(a == lab and b == lab for a, b in zip(y, p))
        fp = sum(a != lab and b == lab for a, b in zip(y, p))
        fn = sum(a == lab and b != lab for a, b in zip(y, p))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        out[lab] = {"precision": round(prec, 4), "recall": round(rec, 4),
                    "f1": round(2 * prec * rec / (prec + rec), 4) if prec + rec else 0.0}
    present = [l for l in LABELS if l in y]  # don't average in classes the set lacks
    out["macro_f1"] = round(sum(out[l]["f1"] for l in present) / len(present), 4)
    return out


def evaluate(model: Wary, rows: list[dict]) -> dict:
    th = model.thresholds
    probs = [model.predict_proba(r["text"]) for r in rows]
    y = [r["label"] for r in rows]
    argmax = [max(p, key=p.get) for p in probs]
    final = [verdict(p, th) for p in probs]
    safe_idx = [i for i, l in enumerate(y) if l == "safe"]
    scam_idx = [i for i, l in enumerate(y) if l == "scam"]

    res = {
        "n": len(rows),
        "labels": dict(Counter(y)),
        "argmax": f1s(y, argmax),
        # threshold view: "flagged" = p(scam) >= calibrated scam threshold
        "scam_recall_at_threshold": rate(sum(probs[i]["scam"] >= th["scam"] for i in scam_idx), len(scam_idx)),
        "safe_flagged_scam_rate": rate(sum(probs[i]["scam"] >= th["scam"] for i in safe_idx), len(safe_idx)),
        # what users actually see, via verdict()
        "verdict_confusion": {t: dict(Counter(final[i] for i in range(len(y)) if y[i] == t))
                              for t in LABELS if t in y},
        "verdict_scam_or_suspicious_recall": rate(sum(final[i] in ("scam", "suspicious") for i in scam_idx), len(scam_idx)),
        "verdict_safe_scam_rate": rate(sum(final[i] == "scam" for i in safe_idx), len(safe_idx)),
        "verdict_safe_warned_rate": rate(sum(final[i] in ("scam", "suspicious") for i in safe_idx), len(safe_idx)),
    }
    by_cat = defaultdict(lambda: [0, 0])
    for r, f in zip(rows, final):
        if r.get("category"):
            hit = (f in ("scam", "suspicious")) == (r["label"] == "scam")
            by_cat[f'{r["label"]}/{r["category"]}'][0] += hit
            by_cat[f'{r["label"]}/{r["category"]}'][1] += 1
    if by_cat:
        res["per_category_correct"] = {k: rate(*v) for k, v in sorted(by_cat.items())}
    return res


def pct(r):
    return f'{100 * r["value"]:.1f}% ({r["k"]}/{r["n"]}, 95% CI {100 * r["ci95"][0]:.1f}–{100 * r["ci95"][1]:.1f}%)'


def section(name: str, m: dict) -> list[str]:
    info = m["model"]
    L = [f"## {name}\n",
         f"{info['size']}, ~{info['latency_ms']} ms/message. Thresholds: `{json.dumps(info['thresholds'])}`.\n"]
    for split in ("test", "modern_eval"):
        r = m[split]
        L.append(f"### {split} ({r['n']} messages: {r['labels']})\n")
        a = r["argmax"]
        L.append("| class | precision | recall | F1 |\n|---|---|---|---|")
        for lab in LABELS:
            if lab in r["labels"]:
                L.append(f"| {lab} | {a[lab]['precision']:.3f} | {a[lab]['recall']:.3f} | {a[lab]['f1']:.3f} |")
        L.append(f"\nMacro-F1 (argmax): **{a['macro_f1']:.3f}**\n")
        L.append(f"- Scams warned about by `verdict()` (scam or suspicious): **{pct(r['verdict_scam_or_suspicious_recall'])}**")
        L.append(f"- Safe messages shown as SCAM: **{pct(r['verdict_safe_scam_rate'])}**")
        L.append(f"- Safe messages warned about (scam or suspicious): {pct(r['verdict_safe_warned_rate'])}")
        L.append(f"- Verdict confusion (true → shown): `{json.dumps(r['verdict_confusion'])}`\n")
        if "per_category_correct" in r:
            L.append("<details><summary>Per category</summary>\n\n| category | correct |\n|---|---|")
            for k, v in r["per_category_correct"].items():
                L.append(f"| {k} | {pct(v)} |")
            L.append("\n</details>\n")
    return L


def to_md(all_m: dict) -> str:
    L = ["# Wary evaluation\n",
         "Generated by `make eval` from the shipped model files. 95% Wilson intervals in the sections below.\n",
         "| model | size | test macro-F1 | test scams warned | test safe→SCAM | modern macro-F1 | modern scams warned | modern safe→SCAM |",
         "|---|---|---|---|---|---|---|---|"]
    for name, m in all_m.items():
        t, d = m["test"], m["modern_eval"]
        f = lambda r: f"{100 * r['value']:.1f}%"
        L.append(f"| {name} | {m['model']['size']} | {t['argmax']['macro_f1']:.3f} | "
                 f"{f(t['verdict_scam_or_suspicious_recall'])} | {f(t['verdict_safe_scam_rate'])} | "
                 f"{d['argmax']['macro_f1']:.3f} | {f(d['verdict_scam_or_suspicious_recall'])} | "
                 f"{f(d['verdict_safe_scam_rate'])} |")
    L.append("")
    for name, m in all_m.items():
        L += section(name, m)
    return "\n".join(L)


def run(model, size: str, test, modern) -> dict:
    t0 = time.perf_counter()
    for r in test[:200]:
        model.predict(r["text"], explain=0)
    latency = (time.perf_counter() - t0) / 200 * 1000
    return {"model": {"size": size, "latency_ms": round(latency, 2), "thresholds": model.thresholds},
            "test": evaluate(model, test), "modern_eval": evaluate(model, modern)}


def main():
    test, modern = load("test"), load("modern_eval")
    results = {"wary-tiny": run(Wary(), f"{DEFAULT_WEIGHTS.stat().st_size / 1024:.0f} KB", test, modern)}
    small_dir = ROOT / "artifacts" / "wary-small"
    if (small_dir / "onnx" / "model_quantized.onnx").exists():
        from wary.small import WarySmall
        mb = (small_dir / "onnx" / "model_quantized.onnx").stat().st_size / 1e6
        results["wary-small (recommended)"] = run(WarySmall(small_dir), f"{mb:.1f} MB", test, modern)
        results["wary-small + tiny ensemble"] = run(WarySmall(small_dir, combine=True),
                                                    f"{mb:.1f} MB + tiny", test, modern)
    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(results, indent=2))
    md = to_md(results)
    (out / "metrics.md").write_text(md)
    print(md[: md.index("## ")])


if __name__ == "__main__":
    main()
