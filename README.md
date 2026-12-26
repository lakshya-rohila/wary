<div align="center">

# 🦉 Wary

**Is this text a scam? A tiny, private, open-source detector that runs on your own device.**

*Be wary. Stay safe.*

[![CI](https://github.com/lakshya-rohila/wary/actions/workflows/ci.yml/badge.svg)](https://github.com/lakshya-rohila/wary/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![wary-tiny on HF](https://img.shields.io/badge/🤗%20wary--tiny-145%20KB-yellow)](https://huggingface.co/lakshyaaaa/wary-tiny)
[![wary-small on HF](https://img.shields.io/badge/🤗%20wary--small-11%20MB-yellow)](https://huggingface.co/lakshyaaaa/wary-small)
![Dependencies](https://img.shields.io/badge/dependencies-0-2f5d50)

[**Try the web demo**](https://lakshya-rohila.github.io/wary/) · [Stay-safe guide](docs/STAY_SAFE.md) · [Report a missed scam](https://github.com/lakshya-rohila/wary/issues/new/choose)

</div>

---

Paste any text message (SMS, WhatsApp, Telegram, any chat) and Wary tells you whether it looks **safe**, like **spam**, or like a **scam**, and *why*:

```console
$ wary "USPS: Your package is on hold. Pay $1.99 redelivery fee at https://usps-redelivery-help.top"

🚨 SCAM   (safe 0%  spam 0%  scam 99%)
   USPS: Your package is on hold. Pay $1.99 redelivery fee at https://usps-redelivery-help.top
   why: a link with an unusual domain ending (.top, .xyz, .click…); a money amount; the word "pay"
   tip: Don't click links, call numbers or share codes. Contact the company through its official app or a number you already trust.
```

## Why Wary?

Scam texts cost people around the world **billions of dollars every year**: fake parcel fees, unpaid tolls, "Hi Mum, new number", fake bank alerts, job and crypto scams. The filters built into phones are closed and miss a lot. Most open models only answer "spam or not", are hundreds of megabytes, or send your messages to a server.

Wary is different:

- 🔒 **Private:** runs 100% on your device. Your messages are never uploaded, logged or shared. The web demo works with Wi-Fi off.
- 🪶 **Tiny:** `wary-tiny` is **145 KB**, smaller than one photo, with zero dependencies in Python and JavaScript. `wary-small` is an 11 MB transformer for higher accuracy.
- ⚡ **Fast:** under 1 ms per message on a laptop CPU.
- 🧭 **Three answers, not two:** it tells *annoying marketing* (spam) apart from *dangerous fraud* (scam), and says **"be careful"** when it's unsure.
- 💬 **Explains itself:** shows the signals behind a verdict, like a lookalike link, a money amount or urgent wording.
- 🛟 **Honest about its limits:** it warns you when a message is empty, too long or not in English, instead of guessing.
- 🌍 **Open:** Apache-2.0 code and weights, public data, a reproducible training pipeline and honest evaluation.

## Two models

| | **wary-tiny** | **wary-small** |
|---|---|---|
| What | Hashed n-grams + logistic regression | Fine-tuned BERT-mini (11M params) |
| Size | **145 KB** | 11.4 MB (int8 ONNX) |
| Needs | Nothing (pure Python / plain JS) | `onnxruntime` (or transformers.js) |
| Scams warned (real test set) | 80.4% | **91.3%** |
| Safe messages wrongly called SCAM | 0.8% | **0.4%** |
| Best for | Browsers, phones, embedded, huge volumes | Best accuracy on a laptop, server or phone app |
| Get it | Built into `pip install wary` | [huggingface.co/lakshyaaaa/wary-small](https://huggingface.co/lakshyaaaa/wary-small) |

## Try it

### In your browser (no install)

Open the **[web demo](https://lakshya-rohila.github.io/wary/)**, paste a message and press **Check message**. Everything runs inside the page. Nothing is sent anywhere.

To run it locally: `make web`, then open <http://localhost:8000>.

### From the terminal

```bash
pip install "wary[small] @ git+https://github.com/lakshya-rohila/wary"
```

```bash
wary "Hi Mum, I lost my phone, this is my new number. Can you pay a bill for me today?"
wary --small "…"                  # use the more accurate transformer
wary --file messages.txt          # one message per line
cat inbox.txt | wary --json       # JSON lines, for scripts
```

Exit codes: `0` safe/spam, `1` suspicious, `2` scam, so you can use it in shell scripts.

### In Python

```python
from wary import Wary

wary = Wary()                       # wary-tiny, bundled, no dependencies
result = wary.predict("Your account is suspended. Verify now: secure-bank-login.click")

result.label     # 'scam'   (one of: safe, spam, suspicious, scam)
result.probs     # {'safe': 0.005, 'spam': 0.002, 'scam': 0.993}
result.reasons   # ['a link with an unusual domain ending …', 'a link', 'the word "account"']
result.notes     # warnings, e.g. "This doesn't look like English…"
```

More accurate, using the transformer (downloads 11 MB once from Hugging Face, then works offline):

```python
from wary.small import WarySmall

small = WarySmall()
small.predict("Hi! Is this Sarah? We met at the conference last week").label   # 'scam'
small.predict_proba_batch(list_of_messages)                                     # fast batches
```

Or in one line: `from wary import check; check("…").label`.

### In JavaScript (browser, Node, Deno, Bun)

```js
// Node / Deno / Bun
const { check } = require("./web");
check("Your parcel is held, pay £1.45 at royalmail-fee.top");
// { label: 'scam', probs: {...}, reasons: [...], notes: [] }
```

```html
<!-- Browser: two files, no build step, works offline -->
<script src="model.js"></script>
<script src="wary.js"></script>
<script>
  WaryJS.loadEmbedded(window.WARY_MODEL_B64).then((wary) => console.log(wary.predict("…")));
</script>
```

To run `wary-small` in the browser, load it with [transformers.js](https://huggingface.co/docs/transformers.js) straight from the Hugging Face repo. Normalize the text with `WaryJS.normalize()` first (see the [model card](https://huggingface.co/lakshyaaaa/wary-small)).

### Platform support

| Platform | wary-tiny | wary-small |
|---|---|---|
| Python 3.9+ on Windows / macOS / Linux (x64, ARM) | ✅ zero deps | ✅ via `onnxruntime` |
| Browser (any modern) | ✅ `web/wary.js`, offline | ✅ transformers.js / onnxruntime-web |
| Node 18+, Deno, Bun | ✅ `web/index.js` | ✅ onnxruntime-node |
| Android / iOS apps | ✅ port ~200 lines, or WebView | ✅ ONNX Runtime Mobile |
| Raspberry Pi / small servers | ✅ | ✅ |
| Any language with ONNX Runtime (C#, Java, Go, Rust, C++) | – | ✅ same `.onnx` file |

## 🛡️ How to protect yourself from text scams

Wary helps, but your own habits matter most. **Read the full [Stay-Safe Guide](docs/STAY_SAFE.md)**, and share it with your family.

### The 5-second rule

1. **Stop.** Scammers create panic: "final notice", "within 24 hours", "account locked".
2. **Don't tap the link** or call the number in the message.
3. **Never share a code** sent to you. No bank or company will ever ask for it.
4. **Check it yourself:** open the official app, or call the number on your card or bill.
5. **Ask someone** you trust. A real emergency can wait two minutes.

### The most common text scams right now

| Scam | What it says | The giveaway |
|---|---|---|
| 📦 Parcel fee | "Your package is on hold, pay $1.99" | Couriers don't text you for tiny fees through odd links |
| 🚗 Unpaid toll | "Final notice: unpaid toll, pay now to avoid fines" | Toll agencies don't threaten by text with links |
| 👩‍👦 "Hi Mum/Dad" | "New number, lost my phone, can you pay something for me?" | Call the old number or ask a question only they'd know |
| 🏦 Fake bank alert | "Suspicious payment. Verify your account here" | Banks never ask you to log in through a text link |
| 🔢 Code theft | "I sent you a code by mistake, please send it back" | That code is the key to *your* account |
| 💼 Task job | "Earn $300/day liking videos, pay to unlock tasks" | Real jobs don't make you pay to work |
| 💘 Wrong number | "Hi, is this Sarah? Oh sorry! Nice to meet you anyway" | A friendly stranger who later talks about crypto |
| 🪙 Crypto "mentor" | "My platform doubled my money, let me show you" | Guaranteed returns don't exist |
| 🏛️ Tax refund | "You're owed a refund, claim before it expires" | Tax offices don't send refund links by text |
| 🔐 Account suspended | "Your Netflix/Apple/PayPal is suspended, update payment" | Open the real app instead |

### Already clicked, paid or shared a code?

1. **Call your bank now** using the number on your card. Ask them to block the payment and the card.
2. **Change your passwords** (email first) and turn on two-step verification.
3. **Report it.** Forward scam texts to **7726** (US, UK, Canada), or use your country's channel. [See the full list](docs/STAY_SAFE.md).
4. **Don't feel ashamed.** Scammers are professionals, and anyone can be fooled. Reporting protects others.

## How it works

```
message ─► normalize ─► wary-tiny:  char + word n-grams ─► hash ─► int8 linear model ─┐
           links→<url>                                                                ├─► probabilities ─► verdict + reasons
           £5→<money>   wary-small: WordPiece tokens ─► 4-layer BERT (int8 ONNX) ─────┘
```

1. **Normalize:** links, money, phone numbers and codes become tokens like `<url> <odd_tld>`, `<money>` and `<phone>`, so the models learn the *pattern* ("a lookalike link and a fee") instead of memorising one scammer's domain.
2. **wary-tiny:** character n-grams catch obfuscation (`Amaz0n`, `PayPaI`), and word pairs catch meaning ("verify account"). The logistic regression is pruned and quantized to 8-bit.
3. **wary-small:** a 4-layer BERT reads the whole message in context, which is how it spots harmless-sounding "wrong number" openers.
4. **Verdict:** **SCAM** only when scam is the model's top answer, and **suspicious** when the scam probability passes a threshold calibrated so that about 1% of real safe messages would cross it. Reasons come from wary-tiny's readable features.

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Results

Measured on the shipped model files. Full report: [reports/metrics.md](reports/metrics.md). Method: [docs/EVALUATION.md](docs/EVALUATION.md).

| | wary-tiny | **wary-small** |
|---|---|---|
| **Real messages** (599, never seen in training) | | |
| Scams warned about (scam or suspicious) | 80.4% (95% CI 67–89%) | **91.3%** (80–97%) |
| Safe messages wrongly shown as SCAM | 0.8% (0.3–2.0%) | **0.4%** (0.1–1.4%) |
| Macro-F1 | 0.876 | 0.854 |
| **New scam styles** (352, held-out template groups) | | |
| Scams warned about | 92.4% | **94.5%** |
| Safe messages wrongly shown as SCAM | 6.2% | **1.9%** |
| "Wrong number" romance scams caught | 59% | **86%** |

**Be aware of its limits:**
- It's **English only** for now. Other languages get a warning note instead of a confident answer.
- **Unfamiliar but genuine notifications** (some receipts and bank alerts) can still get a "be careful".
- **Scammers change tactics**, so Wary needs fresh reports to keep up. [Help it learn](#contributing).
- The real test set has only 46 scams, so the confidence intervals are wide.

> ⚠️ Wary is a helper, not a guarantee. A "safe" result does not prove a message is safe. When in doubt, don't click.

## Train it yourself

Everything trains on a laptop: wary-tiny in under a minute on CPU, wary-small in a few minutes (Apple Silicon, CUDA or CPU).

```bash
git clone https://github.com/lakshya-rohila/wary && cd wary
make setup          # venv + dependencies (uses uv)
make all            # download data → train both → export → evaluate
make test           # unit tests + Python/JS parity
```

See [docs/TRAINING.md](docs/TRAINING.md).

## Project structure

```
wary/
├── src/wary/            # the package: normalize, features, model, small (ONNX), explain, CLI
│   └── weights/         # wary-tiny.json.gz (145 KB, the whole model)
├── web/                 # offline web demo + wary.js (JS runtime) + npm entry
├── training/            # download → prepare → train → export → evaluate (tiny + small)
│   └── synth/           # synthetic modern scams + look-alike legit messages
├── data/                # processed splits, community contributions
├── reports/             # evaluation reports
├── tests/               # pytest, incl. Python ↔ JS parity and edge cases
└── docs/                # architecture, labeling, training, evaluation, roadmap, stay-safe guide
```

## Contributing

You can help even if you've never written code:

- 🚨 **[Report a scam Wary missed](https://github.com/lakshya-rohila/wary/issues/new?template=missed_scam.yml)**. Remove names, numbers and account details first.
- ✅ **[Report a false alarm](https://github.com/lakshya-rohila/wary/issues/new?template=false_positive.yml)** on a genuine message.
- 🏷️ **Add labeled data** following the [labeling guide](docs/LABELING.md).
- 🌍 **Help with other languages** (see the [roadmap](docs/ROADMAP.md)).
- 🧑‍💻 **Improve the code:** start with [CONTRIBUTING.md](CONTRIBUTING.md).

Please follow our [Code of Conduct](CODE_OF_CONDUCT.md). Security issues: [SECURITY.md](SECURITY.md).

## Privacy

Wary never sends your messages anywhere: not to us, not to a cloud API, not to analytics.
- wary-tiny makes no network calls at all.
- wary-small downloads its model file once from Hugging Face, then runs offline. Your messages are never sent.
- The web demo has a Content-Security-Policy that blocks all outgoing connections.

## Roadmap

- **v0.2:** more real, redacted community data, fewer false alarms
- **v0.3:** Android app, iOS share sheet, browser extension
- **v1.0:** Spanish, Portuguese, French, Indonesian, Hindi

Full list: [docs/ROADMAP.md](docs/ROADMAP.md).

## Acknowledgements and citation

Wary is trained on two public datasets (both CC BY 4.0). Thank you to their authors:

- Almeida, Gómez Hidalgo & Yamakami (2011). *SMS Spam Collection.* UCI Machine Learning Repository.
- Mishra & Soni (2022). *SMS Phishing Dataset for Machine Learning and Pattern Recognition.* Mendeley Data. doi:10.17632/f45bkkt8pr.1

wary-small is fine-tuned from [prajjwal1/bert-mini](https://huggingface.co/prajjwal1/bert-mini) (Bhargava et al., 2021; Turc et al., 2019).

If Wary helps your research:

```bibtex
@software{wary2026,
  title  = {Wary: a tiny on-device scam text detector},
  author = {Wary contributors},
  year   = {2026},
  url    = {https://github.com/lakshya-rohila/wary}
}
```

## License

Code and model weights: [Apache-2.0](LICENSE). Datasets keep their original CC BY 4.0 licenses; see [DATASET_CARD.md](DATASET_CARD.md).
