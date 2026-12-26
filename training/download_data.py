"""Download Wary's public training datasets into data/raw/.

Both sources are CC BY 4.0. Files are verified by SHA-256 so a changed or
tampered upstream file is caught before it ever reaches training.
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"

SOURCES = [
    {
        "name": "uci_sms_spam",
        "url": "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip",
        "file": "uci_sms_spam.zip",
        "sha256": "1587ea43e58e82b14ff1f5425c88e17f8496bfcdb67a583dbff9eefaf9963ce3",
        "cite": "Almeida, Gómez Hidalgo & Yamakami (2011). SMS Spam Collection. UCI ML Repository. CC BY 4.0.",
    },
    {
        "name": "mendeley_smishing",
        "url": "https://data.mendeley.com/public-files/datasets/f45bkkt8pr/files/"
        "edb361de-918d-469f-9106-e84823830665/file_downloaded",
        "file": "mendeley_smishing.zip",
        "sha256": "9bbf3188fdad81495d8e82825648b9b63b53fc86841a3d26c02629990b233cc3",
        "cite": "Mishra & Soni (2022). SMS Phishing Dataset for Machine Learning and Pattern "
        "Recognition. Mendeley Data, V1. doi:10.17632/f45bkkt8pr.1. CC BY 4.0.",
    },
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(src: dict) -> None:
    dest = RAW / src["file"]
    if not dest.exists():
        print(f"↓ {src['name']}  {src['url'][:70]}…")
        req = urllib.request.Request(src["url"], headers={"User-Agent": "wary-dataset-fetcher"})
        with urllib.request.urlopen(req, timeout=60) as r:
            dest.write_bytes(r.read())
    digest = sha256(dest)
    if src["sha256"] and digest != src["sha256"]:
        dest.unlink()
        sys.exit(f"✗ checksum mismatch for {src['name']}: got {digest}")
    print(f"✓ {src['name']}  sha256={digest[:16]}…  ({dest.stat().st_size // 1024} KB)")
    out = RAW / src["name"]
    out.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest) as z:
        for member in z.namelist():
            # refuse path traversal in archive member names
            target = (out / member).resolve()
            if not str(target).startswith(str(out.resolve())):
                sys.exit(f"✗ unsafe path in archive: {member}")
        z.extractall(out)


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for src in SOURCES:
        fetch(src)
    print("Done. Please cite the sources (see DATASET_CARD.md).")


if __name__ == "__main__":
    main()
