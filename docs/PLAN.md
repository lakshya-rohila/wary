# Project plan: Wary v0.1 (as approved, kept for history)

> *"Be wary. Stay safe."*

## Context
Scam texts (fake parcel fees, unpaid tolls, "Hi Mum", fake bank alerts, job and crypto scams) cost people billions every year. Spam filters in phones are closed, and open models are either big, out of date, or only say spam/not spam. **Wary** is a tiny, open model (code + weights + dataset) that sorts an SMS/WhatsApp-style message into **safe / spam / scam**, runs fully on-device (browser, laptop, later phone), and explains *why* it flagged a message. The audience is global, v1 is **English only**, and the user will create the git repo and push to GitHub at the end (I run no git commands).

## Decisions (made with the user)
- **Name:** Wary. Folder `~/Desktop/Wary`. Models `wary-tiny` (v1) and `wary-small` (v2).
- **Languages:** English only in v1. Multilingual is on the roadmap.
- **Labels:** `safe` (normal/legit, including real OTPs and bank alerts), `spam` (unwanted marketing, no fraud), `scam` (tries to steal money, data or credentials).
- **Deliverables v1** (defaults, since the question went unanswered): Python package + `wary` CLI, offline web demo for GitHub Pages, Hugging Face–ready model card. Android app goes to v2.
- **Licenses:** Apache-2.0 for code and weights; dataset keeps its sources' licenses (both CC BY 4.0), and synthetic data is CC BY 4.0.

## Model design
**wary-tiny (v1):** hashed character n-grams (2–5) + word uni/bigrams → multinomial logistic regression.
- Char n-grams survive obfuscation (`P@yPaI`, `fr33`, odd spacing) and need no tokenizer.
- Normalization replaces URLs, phones, amounts and codes with tokens (`<URL>`, `<PHONE>`, `<MONEY>`, `<CODE>`), plus URL hints such as `<SHORT_URL>`, `<IP_URL>` and `<ODD_TLD>`.
- A deterministic FNV-1a hash into 2^18 buckets. Weights are pruned and int8-quantized into one `wary-tiny.json.gz` (target **< 1 MB**).
- Inference is pure Python (no numpy needed) and a matching ~150-line JS version, so it runs anywhere. "Why" = top-weighted n-grams that fired.

**wary-small (v2, later):** a small BERT (~11M params) fine-tuned, then exported to int8 ONNX (~12 MB) for transformers.js. Planned in docs only for now.

## Data
1. **SMS Phishing Dataset** (Mishra & Soni 2022, Mendeley Data, CC BY 4.0). About 5.9k messages, already labeled ham/spam/smishing, so it maps straight onto our 3 labels.
2. **UCI SMS Spam Collection** (CC BY 4.0). 5.5k messages labeled ham/spam. Spam is relabeled into spam vs scam with keyword rules, and the uncertain ones are listed for manual review.
3. **Modern scam seed set**, which I write myself: about 400 synthetic 2023–2026 scam patterns (parcel, toll, "Hi Mum", task/job, pig-butchering wrong-number, crypto, bank/OTP theft, tax refund, account suspended, prize). Plus about 300 **hard negatives**: real-looking legit OTPs, delivery notices, bank alerts, appointment reminders. Tagged `source=synthetic`.
4. `training/synth/generate.py`: optional script to scale synthetic data with an LLM API (user's own key), with dedupe and diversity filters.

Rules: dedupe on normalized text across all splits; **the test set is real data only**; a separate `modern-scams` eval set uses held-out synthetic templates.

> Downloads need your OK, and approving this plan gives it: UCI `sms+spam+collection.zip` (~200 KB, archive.ics.uci.edu) and the Mendeley SMS Phishing Dataset CSV (~1 MB, data.mendeley.com). They go into `data/raw/` (gitignored) and are opened only by the prepare script.

## Metrics
- **Scam recall at ≤ 1% false-scam rate on safe messages.** Flagging a real bank alert as a scam ruins trust, so this is the headline number.
- Macro-F1, a confusion matrix, per-source and per-scam-type slices, and model size and latency.

## Project layout (`~/Desktop/Wary`)
```
README.md  LICENSE  MODEL_CARD.md  DATASET_CARD.md  CONTRIBUTING.md
CODE_OF_CONDUCT.md  SECURITY.md  CHANGELOG.md  Makefile  pyproject.toml  .gitignore
docs/      PLAN.md  STAY_SAFE.md (public scam-safety guide)  LABELING.md
           ARCHITECTURE.md  TRAINING.md  EVALUATION.md  ROADMAP.md
src/wary/  __init__.py  normalize.py  features.py  model.py  explain.py  cli.py
           weights/wary-tiny.json.gz
training/  download_data.py  prepare.py  train_tiny.py  evaluate.py  export.py
           synth/seed_scams.jsonl  seed_hard_negatives.jsonl  generate.py
data/      README.md  raw/ (gitignored)  processed/
web/       index.html  wary.js  style.css   (100% offline, GitHub Pages)
tests/     test_normalize.py  test_features.py  test_model.py  test_cli.py
           test_js_parity.py (Python vs JS give identical hashes and scores)
.github/workflows/ci.yml  .github/ISSUE_TEMPLATE/ (bug, false-positive report, new scam sample)
```

## Steps
1. **Scaffold:** folder, `pyproject.toml` (package `wary`, CLI `wary`), uv venv, `.gitignore`, LICENSE, Makefile (`make data train eval export test web`).
2. **Docs first draft:** PLAN, LABELING (label rules + edge cases), ARCHITECTURE, ROADMAP, CONTRIBUTING, CoC, SECURITY, STAY_SAFE.
3. **Data:** download → `prepare.py` (normalize, map labels, dedupe, stratified split, real-only test) → write seed synthetic sets.
4. **Train + eval:** `train_tiny.py` (class weights, C sweep on validation) → `evaluate.py` (writes `reports/metrics.json` + markdown).
5. **Export + package:** prune/quantize → `wary-tiny.json.gz`. Then `model.py`, `explain.py`, CLI (`wary "text"`, `wary --file`, `--json`, `--explain`).
6. **Web demo:** paste a message → verdict, confidence, highlighted reasons, safety tips. No network calls.
7. **Tests + CI:** pytest, JS parity test via node, GitHub Actions.
8. **Final docs with real numbers:** README (what it is, quick start, CLI/Python/web usage, how it works, results table, how to protect yourself, limits, contributing, citation), MODEL_CARD, DATASET_CARD.

**Your part (learning mode):** you'll write `verdict()` in `src/wary/model.py`, the 5–10 lines that turn the three probabilities into the final label. It decides how cautious Wary is: the threshold for "scam", and whether to say "suspicious" when unsure. I'll set up the function and explain the trade-offs when we get there.

## Verification
- `make test`: unit tests, plus Python/JS parity on 200 messages (same score to 1e-6).
- `make eval`: report shows scam recall at ≤1% FPR and macro-F1 on the real test set, plus the modern-scams set. I'll report the real numbers whatever they are.
- `wary "Your parcel is held, pay $1.99 fee: bit.ly/x"` → scam with reasons; a real OTP text → safe.
- Open `web/index.html` in the browser pane and check that the verdict works with the network off.
- Weights file is < 1 MB; `pip install -e .` works in a clean venv.
- Hand-off: a list of git commands for the user to run themselves.
