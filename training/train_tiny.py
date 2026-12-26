"""Train wary-tiny: multinomial logistic regression on hashed n-grams.

Sweeps the regularisation strength C on the validation set, keeps the best
macro-F1 model, and saves full-precision weights to artifacts/model.npz.
training/export.py then prunes + quantizes them into the shipped file.
"""
from __future__ import annotations

import inspect
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from wary.features import DIM, vectorize

LABELS = ["safe", "spam", "scam"]
DATA = ROOT / "data" / "processed"
ART = ROOT / "artifacts"
C_GRID = [1, 2, 4, 8, 16, 32, 64]


def load(name: str) -> list[dict]:
    return [json.loads(l) for l in (DATA / f"{name}.jsonl").read_text("utf-8").splitlines() if l]


def to_matrix(rows: list[dict]):
    indptr, indices, values = [0], [], []
    for r in rows:
        vec, _ = vectorize(r["text"])
        indices.extend(vec.keys())
        values.extend(vec.values())
        indptr.append(len(indices))
    X = csr_matrix((np.array(values, dtype=np.float32), indices, indptr), shape=(len(rows), DIM))
    y = np.array([LABELS.index(r["label"]) for r in rows])
    return X, y


def make_clf(C: float) -> LogisticRegression:
    # scikit-learn >= 1.10 renamed C to alpha (= 1/C); support both.
    params = inspect.signature(LogisticRegression).parameters
    reg = {"alpha": 1.0 / C} if "alpha" in params else {"C": C}
    return LogisticRegression(class_weight="balanced", max_iter=3000, **reg)


def main():
    ART.mkdir(exist_ok=True)
    train, val = load("train"), load("val")
    t0 = time.time()
    Xtr, ytr = to_matrix(train)
    Xva, yva = to_matrix(val)
    print(f"featurized {len(train)} train / {len(val)} val in {time.time() - t0:.1f}s")

    best = None
    for C in C_GRID:
        clf = make_clf(C)
        clf.fit(Xtr, ytr)
        f1 = f1_score(yva, clf.predict(Xva), average="macro")
        print(f"  C={C:<3} val macro-F1={f1:.4f}")
        if best is None or f1 > best[0]:
            best = (f1, C, clf)

    f1, C, clf = best
    print(f"\nbest C={C} (val macro-F1 {f1:.4f})")
    print(classification_report(yva, clf.predict(Xva), target_names=LABELS, digits=3))
    np.savez_compressed(ART / "model.npz", W=clf.coef_.astype(np.float32),
                        b=clf.intercept_.astype(np.float32), C=C)
    print(f"saved {ART / 'model.npz'}")


if __name__ == "__main__":
    main()
