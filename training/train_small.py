"""Train wary-small: fine-tune a small BERT on Wary's data, export to ONNX.

  base model   prajjwal1/bert-mini (4 layers, 256 hidden, ~11M params, MIT license)
  input        wary.normalize(text): links/money/phones become <url>/<money>/<phone>
               tokens, exactly like wary-tiny, so both models see the same signal
  output       artifacts/wary-small/            Hugging Face format (safetensors)
               artifacts/wary-small/onnx/       model.onnx + model_quantized.onnx (int8)
               artifacts/wary-small/wary.json   thresholds + how to preprocess

Runs on Apple Silicon (MPS), CUDA or CPU. A few minutes on a laptop.
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import hf_hub_download
from sklearn.metrics import f1_score
from tokenizers import BertWordPieceTokenizer
from transformers import BertConfig, BertForSequenceClassification, PreTrainedTokenizerFast

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from wary.normalize import normalize

LABELS = ["safe", "spam", "scam"]
BASE = "prajjwal1/bert-mini"
OUT = ROOT / "artifacts" / "wary-small"
MAX_LEN = 128
SEED = 42


def load(name):
    p = ROOT / "data" / "processed" / f"{name}.jsonl"
    return [json.loads(line) for line in p.read_text("utf-8").splitlines() if line]


def build_tokenizer() -> PreTrainedTokenizerFast:
    """bert-mini ships only vocab.txt: build the WordPiece tokenizer from it.

    Saved as tokenizer.json, which transformers, transformers.js and the
    `tokenizers` library all load directly.
    """
    wp = BertWordPieceTokenizer(hf_hub_download(BASE, "vocab.txt"), lowercase=True)
    tok = PreTrainedTokenizerFast(tokenizer_object=wp._tokenizer, unk_token="[UNK]",
                                  sep_token="[SEP]", pad_token="[PAD]", cls_token="[CLS]",
                                  mask_token="[MASK]", model_max_length=MAX_LEN)
    tok.model_input_names = ["input_ids", "token_type_ids", "attention_mask"]
    assert len(tok) == 30522 and "[UNK]" not in tok.tokenize("pay the fee"), "tokenizer broken"
    return tok


def device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def encode(tok, rows):
    enc = tok([normalize(r["text"]) for r in rows], truncation=True, max_length=MAX_LEN,
              padding=True, return_tensors="pt")
    y = torch.tensor([LABELS.index(r["label"]) for r in rows])
    return enc, y


@torch.no_grad()
def predict(model, tok, rows, dev, bs=128):
    model.eval()
    out = []
    for i in range(0, len(rows), bs):
        enc, _ = encode(tok, rows[i : i + bs])
        logits = model(**{k: v.to(dev) for k, v in enc.items()}).logits
        out.append(torch.softmax(logits.float(), -1).cpu().numpy())
    return np.concatenate(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--bs", type=int, default=32)
    args = ap.parse_args()

    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    dev = device()
    train, val = load("train"), load("val")
    tok = build_tokenizer()
    # bert-mini's config.json has no model_type, so use the BERT classes directly.
    config = BertConfig.from_pretrained(BASE, num_labels=3, id2label=dict(enumerate(LABELS)),
                                        label2id={lab: i for i, lab in enumerate(LABELS)})
    model = BertForSequenceClassification.from_pretrained(BASE, config=config).to(dev)

    counts = np.bincount([LABELS.index(r["label"]) for r in train], minlength=3)
    weights = torch.tensor(len(train) / (3 * counts), dtype=torch.float32, device=dev)
    loss_fn = torch.nn.CrossEntropyLoss(weight=weights)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    steps = args.epochs * ((len(train) + args.bs - 1) // args.bs)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=args.lr, total_steps=steps, pct_start=0.1)
    yva = [LABELS.index(r["label"]) for r in val]

    best = (-1.0, None)
    print(f"device={dev} train={len(train)} val={len(val)} params={sum(p.numel() for p in model.parameters()) / 1e6:.1f}M")
    for epoch in range(1, args.epochs + 1):
        model.train()
        random.shuffle(train)
        t0, total = time.time(), 0.0
        for i in range(0, len(train), args.bs):
            enc, y = encode(tok, train[i : i + args.bs])
            logits = model(**{k: v.to(dev) for k, v in enc.items()}).logits
            loss = loss_fn(logits, y.to(dev))
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            total += loss.item()
        f1 = f1_score(yva, predict(model, tok, val, dev).argmax(1), average="macro")
        print(f"epoch {epoch}: loss {total / (len(train) / args.bs):.4f}  val macro-F1 {f1:.4f}  ({time.time() - t0:.0f}s)")
        if f1 > best[0]:
            best = (f1, {k: v.detach().cpu().clone() for k, v in model.state_dict().items()})

    print(f"best val macro-F1 {best[0]:.4f}")
    model.load_state_dict(best[1])
    model.to("cpu").eval()
    if OUT.exists():
        shutil.rmtree(OUT)
    model.save_pretrained(OUT, safe_serialization=True)
    tok.save_pretrained(OUT)
    print(f"saved {OUT}")


if __name__ == "__main__":
    main()
