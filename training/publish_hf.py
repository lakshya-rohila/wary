"""Upload wary-tiny and wary-small to the Hugging Face Hub.

Needs a one-time login on this machine (`hf auth login`, with a *write* token);
the token stays in your Hugging Face cache and is never read by this script.

    python training/publish_hf.py                 # both repos
    python training/publish_hf.py --only tiny
    python training/publish_hf.py --dry-run       # just show what would be uploaded
"""
from __future__ import annotations

import argparse
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER = "lakshyaaaa"


def stage_tiny(d: Path) -> None:
    shutil.copy(ROOT / "MODEL_CARD.md", d / "README.md")
    shutil.copy(ROOT / "src/wary/weights/wary-tiny.json.gz", d)
    shutil.copy(ROOT / "web/wary.js", d)
    shutil.copy(ROOT / "LICENSE", d)
    shutil.copy(ROOT / "reports/metrics.md", d / "metrics.md")


def stage_small(d: Path) -> None:
    src = ROOT / "artifacts" / "wary-small"
    if not (src / "onnx" / "model_quantized.onnx").exists():
        raise SystemExit("No wary-small export. Run: make train-small export-small")
    shutil.copytree(src, d, dirs_exist_ok=True)
    shutil.copy(ROOT / "docs/MODEL_CARD_SMALL.md", d / "README.md")
    shutil.copy(ROOT / "LICENSE", d)
    shutil.copy(ROOT / "reports/metrics.md", d / "metrics.md")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["tiny", "small"])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    from huggingface_hub import HfApi
    api = HfApi()
    if not args.dry_run:
        who = api.whoami()["name"]
        if who != USER:
            raise SystemExit(f"Logged in as {who!r}, expected {USER!r}. Run: hf auth login")

    jobs = [("tiny", f"{USER}/wary-tiny", stage_tiny), ("small", f"{USER}/wary-small", stage_small)]
    for key, repo, stage in jobs:
        if args.only and args.only != key:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            stage(d)
            files = sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file())
            size = sum((d / f).stat().st_size for f in files) / 1e6
            print(f"{repo}: {len(files)} files, {size:.1f} MB → {files}")
            if args.dry_run:
                continue
            api.upload_folder(repo_id=repo, repo_type="model", folder_path=d,
                              commit_message="Wary v0.1.0")
            print(f"  ✓ https://huggingface.co/{repo}")


if __name__ == "__main__":
    main()
