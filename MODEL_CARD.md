---
language: en
license: apache-2.0
library_name: wary
pipeline_tag: text-classification
tags: [scam-detection, phishing, smishing, spam, sms, on-device, tiny-ml, privacy]
metrics: [f1, recall]
---

# 🦉 wary-tiny v0.1.0

A **145 KB** on-device classifier that labels an English text message (SMS, WhatsApp, any chat) as **safe**, **spam** or **scam**, says *why*, and runs with **zero dependencies** in Python and plain JavaScript.

Part of [**Wary**](https://github.com/lakshya-rohila/wary): *Be wary. Stay safe.* The bigger sibling is [wary-small](https://huggingface.co/lakshyaaaa/wary-small).

## Quick start

```bash
pip install git+https://github.com/lakshya-rohila/wary
wary "USPS: package on hold, pay $1.99 at usps-redelivery-help.top"
```

```python
from wary import Wary
r = Wary().predict("Your parcel is held, pay £1.45 at royalmail-fee.top")
r.label, r.probs, r.reasons, r.notes
# ('scam', {'safe': …, 'spam': …, 'scam': …}, ['a link with an unusual domain ending …', …], [])
```

Using this repo's file directly: `Wary("wary-tiny.json.gz")` in Python, or `new WaryJS.Wary(JSON.parse(gunzip(file)))` with [`wary.js`](https://github.com/lakshya-rohila/wary/blob/main/web/wary.js) in JavaScript.

## Model details

| | |
|---|---|
| Type | Multinomial logistic regression on hashed char (2–5) + word (1–2) n-grams of normalized text |
| Size | 60,000 hash buckets × 3 classes, int8, gzipped JSON: **145 KB** |
| Runtimes | Pure Python (no deps) and plain JavaScript (no deps), verified to give identical scores |
| Speed | ~0.4 ms per message in Python on a laptop |
| Labels | `safe`, `spam`, `scam`. The verdict layer adds `suspicious` when p(scam) clears a calibrated threshold |
| License | Apache-2.0 |

## Intended use

- **For:** helping people judge a suspicious message on their own device; offline/private pre-filters in apps; research baselines.
- **Not for:** automatic punitive decisions (blocking, reporting people) without human review; non-English text; long emails; proof that a message is safe.

## Training data

5,743 training messages: the Mendeley SMS Phishing Dataset (CC BY 4.0), the UCI SMS Spam Collection (CC BY 4.0), and 951 synthetic modern scam, spam and look-alike legit messages. See the [dataset card](https://github.com/lakshya-rohila/wary/blob/main/DATASET_CARD.md).

## Evaluation

On the shipped file, with 95% Wilson intervals ([full report](https://github.com/lakshya-rohila/wary/blob/main/reports/metrics.md)):

| | Real test set (599) | New scam styles, held out (352) |
|---|---|---|
| Scams warned about (scam or suspicious) | 80.4% (67–89%) | 92.4% (87–96%) |
| Safe messages wrongly shown as SCAM | 0.8% (0.3–2.0%) | 6.2% (3.4–11.1%) |
| Macro-F1 | 0.876 | 0.905 |

## Limitations and risks

- **English only.** Non-English input gets a warning note.
- **Genuine notifications in unfamiliar formats** can be over-flagged. wary-small is much better at this (1.9% vs 6.2%).
- **Harmless-looking openers** ("Is this Sarah?") are often missed (59% caught). wary-small catches 86%.
- **Scammers adapt.** The model needs regular retraining on fresh reports.
- **Evasion is possible:** it's a linear model with published weights. Treat it as one signal, not a gate.
- **Data age and region:** the real data is from 2011–2022, mostly UK/Singapore/India SMS.

## Ethical considerations

Everything runs on-device, so message text never leaves the user's device. A "safe" verdict is never presented as a guarantee: Wary's apps always add safety advice. Contributed data must be redacted.

## Citation

```bibtex
@software{wary2026,
  title  = {Wary: a tiny on-device scam text detector},
  author = {Wary contributors},
  year   = {2026},
  url    = {https://github.com/lakshya-rohila/wary}
}
```
