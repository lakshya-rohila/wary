# Changelog

## 0.1.0 (2026-12-26)

First release.

- `wary-tiny`: 145 KB English safe / spam / scam classifier (hashed char + word n-grams, int8 logistic regression)
- `wary-small`: fine-tuned BERT-mini (11M params), int8 ONNX (11.4 MB). Best accuracy, now the recommended model (`wary --small`, `WarySmall()`), published on Hugging Face
- Verdict policy with a calibrated "suspicious" band; input notes for empty, too-long and non-English messages
- 635 hand-written v2 training examples; npm-ready JS entry with TypeScript types
- Zero-dependency Python package with `wary` CLI and `Wary().predict()` API, plus plain-English reasons
- Offline web demo (`web/`) with a matching JS runtime, verified identical to Python by tests
- Reproducible training pipeline with checksum-pinned public datasets and a synthetic modern-scam seed set
- Stay-safe guide, model card, dataset card, contribution guides, CI with GitHub Pages deploy
