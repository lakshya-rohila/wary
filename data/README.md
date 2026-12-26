# data/

| Folder | In git? | What |
|---|---|---|
| `raw/` | no (gitignored) | Downloaded source datasets. Recreate with `make data`. |
| `processed/` | yes | `train / val / test / modern_eval .jsonl` + `stats.json`, built by `training/prepare.py`. Text is derived from CC BY 4.0 sources; see [DATASET_CARD.md](../DATASET_CARD.md). |
| `community/` | yes | Your contributed, **redacted** `.jsonl` files. They are added to training automatically. |

Format and labeling rules: [docs/LABELING.md](../docs/LABELING.md).
