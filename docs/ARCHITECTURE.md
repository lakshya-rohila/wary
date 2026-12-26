# Architecture

Wary ships two models that share one preprocessing step and one verdict policy:

- **wary-tiny**: a linear model on hashed n-grams. It is small enough to read in an afternoon and to run on anything.
- **wary-small**: a fine-tuned 4-layer BERT, exported to int8 ONNX, for higher accuracy.

```
message ──► normalize ──► features ──► hash ──► linear model ──► softmax ──► verdict()
           (links,      (char 2-5,   (FNV-1a,   (3 × 60k int8    (p safe,     (safe / spam /
            money,       word 1-2)    2^18       weights)         p spam,      suspicious /
            phones…)                  buckets)                    p scam)      scam)
```

## 1. Normalize (`src/wary/normalize.py`)

- Unicode NFKC + lower case (folds fullwidth tricks such as `ＰＡＹ`).
- Emails → `<email>`.
- Links → `<url>` plus hint tokens and the words inside the domain:
  - `<short_url>` for bit.ly, tinyurl…
  - `<odd_tld>` for .top, .xyz, .click…
  - `<ip_url>` for links to raw IP addresses
  - `<long_url>` for long hyphenated lookalikes
  - so `https://usps-redelivery-help.top` becomes `<url> <odd_tld> <long_url> usps redelivery help`.
- Money (`$1.99`, `£20`, `₹1,500`, `20 dollars`) → `<money>`, phone numbers → `<phone>`, 4–8 digit codes → `<code>`, other standalone numbers → `<num>`.
- Leetspeak inside words is kept (`amaz0n`) so character n-grams can catch it.

## 2. Features (`src/wary/features.py`)

- **Character n-grams, 2–5**, over the padded normalized text. These survive typos, odd spacing and obfuscation without a tokenizer.
- **Word unigrams and bigrams** for meaning ("verify account", "pay fee").
- Each feature string is hashed with **32-bit FNV-1a** into **262,144 buckets**. No vocabulary file ships, and FNV-1a is trivial to reproduce exactly in any language.
- Values are `1 + ln(count)`, then L2-normalized.

## 3. Model

- Multinomial logistic regression (scikit-learn), class-weighted, C picked on validation.
- **Export** (`training/export.py`) keeps the 60,000 buckets with the largest weights, int8-quantizes per class, delta-encodes the indices and gzips everything into a single **~145 KB** JSON file.
- Thresholds are calibrated on validation data *with the quantized model*:
  - `scam`: the p(scam) level at which at most 1% of real safe messages are flagged
  - `suspicious`: the same at 3%

## 4. Verdict (`verdict()` in `src/wary/model.py`)

Turns the three probabilities into what a person sees. This is the policy layer, separate from the model, so you can change how cautious Wary is without retraining:

- **scam** if scam is the top class (a hard "scam" on a real bank alert is the worst error, so this bar is high);
- **suspicious** if p(scam) ≥ the calibrated threshold but scam isn't the top class (a gentle "check first");
- otherwise the top class (safe or spam).

The policy was chosen by comparing three options on validation and test data (see the docstring in `model.py`).

## 4b. Input notes

`input_notes()` adds warnings to `Result.notes` instead of guessing silently: empty input, text longer than 5,000 characters (it's cut, identically in Python and JS), and text that doesn't look like English (mostly non-Latin letters, or 8+ words with no common English word).

## 5. Explanations

For each word or word-pair feature that fired, Wary computes `value × (weight[predicted] − max weight[other classes])` and shows the top few as plain-English reasons. Character n-grams count toward the score but are not shown, because "erif" explains nothing to a person.

## Two runtimes, one behavior

| | Python (`src/wary/`) | JavaScript (`web/wary.js`) |
|---|---|---|
| Dependencies | none | none |
| Used by | CLI, Python API, training/eval | Web demo, any JS app |

The two must agree exactly. Python's `\s`, `\b` and `\d` are Unicode-aware but JavaScript's are ASCII-only, so every regex uses `re.ASCII` and whitespace is spelled out by hand. JS iterates code points (`Array.from`), like Python strings do. `tests/test_js_parity.py` checks normalized text, hashes, raw scores and labels on 200+ messages and edge cases.

## wary-small (`training/train_small.py`, `src/wary/small.py`)

- **Base:** `prajjwal1/bert-mini` (4 layers, 256 hidden, 11.2M params, MIT). Its repo ships only `vocab.txt` and a config without `model_type`, so training builds the WordPiece tokenizer from the vocab with the `tokenizers` library and uses the BERT classes directly.
- **Input:** the same `normalize()` output as wary-tiny, so both models see `<url> <odd_tld> <money>`-style signals.
- **Training:** class-weighted cross-entropy, AdamW + one-cycle schedule, 10 epochs, best epoch by validation macro-F1. Runs on MPS, CUDA or CPU.
- **Export:** ONNX (opset 17) fp32 → dynamic int8 quantization (45 MB → 11.4 MB). Thresholds are calibrated on validation with the int8 model and stored in `wary.json`.
- **Runtime:** `WarySmall` uses ONNX Runtime + `tokenizers` (no PyTorch needed). wary-tiny is loaded next to it to produce readable reasons.
- **Why both:** wary-small catches more scams with fewer false alarms. wary-tiny is 80× smaller and needs nothing, so it's what the web demo and constrained devices use.
