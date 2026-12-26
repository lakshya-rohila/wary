# Roadmap

## v0.1: wary-tiny + wary-small (now)
- [x] 3-label English model (safe / spam / scam), 145 KB, zero-dependency Python + JS
- [x] wary-small: fine-tuned BERT-mini, int8 ONNX (11.4 MB), on Hugging Face
- [x] 635 hand-written v2 examples (legit notifications, wrong-number scams, marketing)
- [x] Input notes for empty / too-long / non-English messages
- [x] npm-ready JS entry (`web/index.js`) with TypeScript types
- [x] CLI, Python API, offline web demo, GitHub Pages deploy
- [x] Reproducible pipeline, checksummed data, Python/JS parity tests, CI
- [x] Stay-safe guide

## v0.2: better data
- [ ] Real, redacted, consented community samples (missed-scam / false-positive issue forms → `data/community/`)
- [ ] More varied *legit* notifications (receipts, OTPs, bank alerts) to cut false alarms
- [ ] Optional LLM paraphrasing script to diversify synthetic data (user's own API key)
- [ ] Human review of `reports/relabel_review.csv`
- [ ] Larger real test set (target: 300+ real scams)

## v0.3: wary-small v2
- [ ] Optional wary-small toggle in the web demo (self-hosted onnxruntime-web, still offline)
- [ ] Knowledge distillation: train wary-tiny on wary-small's soft labels
- [ ] Publish the npm package and a PyPI release

## v0.4: on the phone
- [ ] Android app: on-device SMS checker (share-to-Wary, optional notification listener)
- [ ] iOS: share-sheet extension / Shortcuts action
- [ ] Browser extension for WhatsApp Web / web mail

## v1.0: more languages
- [ ] Spanish, Portuguese, French, Indonesian, Hindi (+ Hinglish) as first targets
- [ ] Per-language test sets built from real reports
