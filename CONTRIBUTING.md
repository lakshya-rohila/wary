# Contributing to Wary

Thank you for wanting to help! Wary is a tiny, private, on-device model that labels text messages as **safe**, **spam** or **scam**. Every contribution, big or small, helps protect real people.

You don't need to be a programmer to help. Some of the most valuable contributions are simply **reporting messages Wary got wrong.**

By taking part, you agree to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

---

## The privacy rule (please read first)

**Never submit real personal data.** Not yours, and definitely not anyone else's.

Before you paste any message into an issue, pull request or data file, replace personal details with placeholders:

| Replace this                     | With this          |
| -------------------------------- | ------------------ |
| People's names                   | `[NAME]`           |
| Phone numbers                    | `[PHONE]`          |
| Bank, card or account numbers    | `[ACCOUNT]`        |
| Email addresses                  | `[EMAIL]`          |
| Home or street addresses         | `[ADDRESS]`        |
| One-time codes, PINs, passwords  | `[CODE]`           |
| Tracking or reference numbers    | `[REF]`            |

**Keep the scam's own link or domain** if you can (for example `parcel-redeliver.top`), because it's a strong signal for the model — but never include a link that contains your personal details or a unique tracking token. If in doubt, replace it with `[LINK]`.

Contributions with real personal data will be edited or removed.

---

## Ways to contribute

### 1. Report a scam Wary missed

Got a scam text that Wary labelled "safe" or "spam"? Open a [**Missed scam**](https://github.com/lakshya-rohila/wary/issues/new?template=missed_scam.yml) issue. Include the redacted message, your country, where you got it (SMS, WhatsApp, email...) and what Wary said.

### 2. Report a false positive

Did Wary flag a real message, such as a genuine bank alert or a delivery notice, as spam or scam? Open a [**False positive**](https://github.com/lakshya-rohila/wary/issues/new?template=false_positive.yml) issue and tell us why you know it's legitimate.

### 3. Add labeled data

Labeled examples are what make Wary smarter. Data is stored as [JSONL](https://jsonlines.org/): one JSON object per line.

- **Synthetic examples** (written by you or generated, not real messages) go in `training/synth/`.
- **Community-reported, redacted real-world examples** go in `data/community/`.

Each line must have these fields:

```json
{"text": "Your parcel is on hold. Pay the $1.99 fee: post-redeliver.top", "label": "scam", "category": "parcel_fee", "source": "synth", "group": "parcel_fee_001"}
```

| Field      | What it means                                                                                         |
| ---------- | ----------------------------------------------------------------------------------------------------- |
| `text`     | The message, with personal details replaced by placeholders.                                          |
| `label`    | Exactly one of `safe`, `spam`, `scam`.                                                                |
| `category` | The type of message, e.g. `parcel_fee`, `bank_alert`, `otp_theft`, `marketing`, `personal`.           |
| `source`   | Where it came from, e.g. `synth`, `community`.                                                        |
| `group`    | An ID shared by near-duplicate variations of the same message, so they stay together in one data split (this stops the model from "cheating" on the test set). |

**How to decide the label** — the full rules are in [docs/LABELING.md](docs/LABELING.md). In short:

- **scam:** tries to steal money, codes, passwords or personal details through deception.
- **spam:** unwanted but not deceptive, such as aggressive marketing.
- **safe:** a normal, legitimate message.

Please also add **safe** examples that look a bit like scams (real bank alerts, real delivery texts, real one-time codes). They help Wary avoid false alarms.

### 4. Improve the code

Bug fixes, faster inference, better tests, a nicer web demo, new integrations — all welcome. For anything large, please open an issue first so we can agree on the approach before you put in the work.

### 5. Translate (on the roadmap)

Version 1 of Wary supports **English only**. More languages are on the roadmap. If you'd like to help with a language, open an issue to say so. Useful early help includes collecting (redacted) scam patterns common in your language and translating [docs/STAY_SAFE.md](docs/STAY_SAFE.md).

---

## Development setup

You'll need Python 3.9+ and [uv](https://docs.astral.sh/uv/).

```bash
uv venv && source .venv/bin/activate && uv pip install -e ".[dev,train]"
```

Common tasks:

```bash
make data     # download public datasets and build train/val/test splits
make train    # train the tiny model
make export   # prune + quantize the model into the shipped weights file
make eval     # evaluate the shipped model on the test sets
make test     # run the test suite
```

Lint with:

```bash
ruff check .
```

**Notes**

- Inference must keep **zero runtime dependencies.** Training dependencies belong in the `train` extra only.
- If your change affects the model, run `make eval` and include the before/after numbers in your pull request.
- Never commit downloaded raw datasets; keep them out of the repository.

---

## Pull request checklist

Before you open a pull request, please check:

- [ ] I have **removed all real personal data** (names, numbers, accounts, codes, addresses).
- [ ] `make test` passes.
- [ ] `ruff check .` passes.
- [ ] New data follows the JSONL format and [docs/LABELING.md](docs/LABELING.md).
- [ ] If the model changed, I've included `make eval` results (before and after).
- [ ] I've updated documentation if behaviour or usage changed.
- [ ] The pull request explains **what** changed and **why**.

---

## Questions?

Open an issue — there are no silly questions. And if you just want to help people stay safe today, share [docs/STAY_SAFE.md](docs/STAY_SAFE.md) with someone you care about.
