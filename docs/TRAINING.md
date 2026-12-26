# Training Wary

wary-tiny trains on a laptop CPU in under a minute. wary-small (the transformer) takes a few minutes on Apple Silicon (MPS), an NVIDIA GPU (CUDA) or, more slowly, a CPU.

## Setup

```bash
git clone https://github.com/lakshya-rohila/wary && cd wary
uv venv && source .venv/bin/activate
uv pip install -e ".[dev,train]"
```

(Plain `python -m venv .venv && pip install -e ".[dev,train]"` works too.)

## Run it

```bash
make data     # download public datasets (checksummed) + build splits
make train    # train, sweep C on validation  → artifacts/model.npz
make export   # prune + quantize + calibrate  → src/wary/weights/wary-tiny.json.gz, web/model.js
make train-small   # fine-tune BERT-mini        → artifacts/wary-small/
make export-small  # ONNX fp32 + int8 + calibrate → artifacts/wary-small/onnx/, wary.json
make eval     # evaluate all shipped models    → reports/metrics.md
make test     # unit tests + Python/JS parity
```

Or all at once: `make all test`.

## What each step does

| Script | Does |
|---|---|
| `training/download_data.py` | Fetches the UCI SMS Spam Collection and the Mendeley SMS Phishing Dataset into `data/raw/`, verifies SHA-256, extracts safely. |
| `training/prepare.py` | Maps labels, relabels UCI spam into spam/scam (Mendeley label first, keyword rule otherwise → `reports/relabel_review.csv`), dedupes on normalized text across all splits, makes a stratified 80/10/10 split of **real** data, adds synthetic + community data to train only, and holds out ~25% of synthetic template groups as `modern_eval`. |
| `training/train_tiny.py` | Featurizes and trains class-weighted logistic regression for C in 1–64, keeps the best validation macro-F1. |
| `training/export.py` | Keeps the top 60k buckets, int8-quantizes, calibrates thresholds on validation with the quantized model, writes the shipped files. |
| `training/train_small.py` | Fine-tunes `prajjwal1/bert-mini` on normalized text (class-weighted, one-cycle LR, best epoch by validation macro-F1). |
| `training/export_small.py` | Exports ONNX fp32 + int8, saves `tokenizer.json`, calibrates thresholds for wary-small alone and for the ensemble. |
| `training/evaluate.py` | Evaluates wary-tiny, wary-small and the ensemble on `test` and `modern_eval`, with 95% Wilson intervals. |
| `training/synth/generate_seeds.py` | Regenerates the synthetic seed data from templates (deterministic). |

## Adding data

1. Put new labeled `.jsonl` files in `data/community/` (format in [LABELING.md](LABELING.md)).
2. `make data train export eval test`.
3. Compare `reports/metrics.md` before and after. **Don't ship if safe-message false alarms go up.**

## Reproducibility

- Fixed seeds everywhere (splits: 42, synthetic generator: 20261226).
- Downloads are checksum-pinned.
- The export is gzipped with `mtime=0`, so identical weights give identical bytes.
- CI's `reproduce` job retrains from scratch on every push.
