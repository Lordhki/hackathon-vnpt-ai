"""Download the fixed Apache-2.0 DistilBERT checkpoint to the isolated local runtime."""

import argparse
import hashlib
import os
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

BASE = "https://huggingface.co/distilbert/distilbert-base-multilingual-cased/resolve/45c032ab32cc946ad88a166f7cb282f58c753c2e"
FILES = {
    "config.json": "67ab80c9a476e7c2d189cd03f95d297b04bd1d90e99765323af155ab6308960e",
    "model.safetensors": "fcf002be901b9ad708e0df430b8d18deaa4b3fe3519e24e9017a5ee17ca2c228",
    "tokenizer.json": "f4a4d5bf7301717e261fafbe26e1eb967f6ba4cb3ae0ab7a29f4642ec229f386",
    "tokenizer_config.json": "0f6d13e6f4da6f9e24f22ada6bc3be571123d858d7c0c05a8a7cd55a9c23c2e8",
    "vocab.txt": "fe0fda7c425b48c516fc8f160d594c8022a0808447475c1a7c6d6479763f310c",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent / ".local/base"
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        target = args.out / name
        if target.is_file() and digest(target) == expected:
            print(name, "OK")
            continue
        with NamedTemporaryFile(dir=args.out, delete=False) as stream:
            temp = Path(stream.name)
        try:
            with (
                urlopen(f"{BASE}/{name}", timeout=90) as response,
                temp.open("wb") as dest,
            ):
                shutil.copyfileobj(response, dest)
            if digest(temp) != expected:
                raise ValueError(f"Tệp tải về sai checksum: {name}")
            os.replace(temp, target)
        finally:
            temp.unlink(missing_ok=True)
        print(name, "OK")


if __name__ == "__main__":
    main()
