# Dataset card: Wary v0.1 training data

## Sources

| Source | License | Raw size | How it's used |
|---|---|---|---|
| **SMS Phishing Dataset for Machine Learning and Pattern Recognition**, Mishra & Soni (2022), Mendeley Data V1, doi:[10.17632/f45bkkt8pr.1](https://doi.org/10.17632/f45bkkt8pr.1) | CC BY 4.0 | 5,971 msgs (ham / spam / smishing) | Labels mapped directly: ham→safe, spam→spam, smishing→scam |
| **SMS Spam Collection**, Almeida, Gómez Hidalgo & Yamakami (2011), [UCI ML Repository](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) | CC BY 4.0 | 5,574 msgs (ham / spam) | ham→safe. Spam takes Mendeley's label when the same message is there, otherwise a keyword rule decides spam vs scam (62 messages, listed in `reports/relabel_review.csv` for human review) |
| **Wary synthetic seed set** (`training/synth/seed_*.jsonl`) | CC BY 4.0 | 408 scam + 300 look-alike safe | Template-generated modern (2023–2026) scam styles across 13 categories, plus hard negatives across 9 legit categories |
| **Wary synthetic v2** (`training/synth/extra_*.jsonl`) | CC BY 4.0 | 202 scam + 312 safe + 121 spam | Hand-written, varied: genuine OTPs/receipts/bank alerts from many countries, "wrong number" romance and other modern scams, real-brand marketing |

Raw files are **not** redistributed in this repo. `make data` downloads them, checksum-verified.

## Processing

1. Normalize (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)) and **dedupe on normalized text across all splits**. Mendeley wins label conflicts. The two real sources overlap heavily.
2. Stratified 80/10/10 split of the **real** data (seed 42).
3. Synthetic data goes to train only. About 25% of template groups per category are held out as `modern_eval`.

## Final splits

| Split | safe | spam | scam | Total |
|---|---|---|---|---|
| train | 4,473 | 466 | 804 | 5,743 |
| val | 504 | 49 | 46 | 599 |
| test (real only) | 504 | 49 | 46 | 599 |
| modern_eval (synthetic, held-out groups) | 160 | 47 | 145 | 352 |

## Synthetic data safety

- Scam links are **invented** lookalike domains, random short links, or IPs from the ranges reserved for documentation (203.0.113.0/24, 198.51.100.0/24, 192.0.2.0/24).
- Phone numbers use fictional or placeholder ranges (US 555-01xx, UK 07700 900xxx / 01632 960xxx, AU 0491 570 xxx, `1800 000 0000`-style). A few well-known corporate vanity numbers appear in legit examples.
- Only common first names are used, never real people.

## Known issues

- Seed-set lines within a group are near-variants (slot-filled templates), so that part is less diverse than its count suggests. The v2 set was written line by line to counter this.
- Some synthetic slots mix regions (an Indian toll tag with a C$ amount). Scammers do this too, but it's less realistic.
- Real data is mostly UK/Singapore/India SMS from 2011–2022.
- The spam/scam boundary in the source labels is not always consistent.

## Citation

Please cite the original datasets if you use this data:

```
Almeida, T.A., Gómez Hidalgo, J.M., Yamakami, A. (2011). Contributions to the Study of SMS Spam Filtering: New Collection and Results. DocEng '11.
Mishra, S., Soni, D. (2022). SMS Phishing Dataset for Machine Learning and Pattern Recognition. Mendeley Data, V1. doi:10.17632/f45bkkt8pr.1
```
