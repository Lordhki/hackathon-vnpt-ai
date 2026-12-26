"""Download missing public reference PDFs for the local workspace."""
import json
from pathlib import Path
from urllib.request import urlopen

DATA = Path(__file__).resolve().parents[1] / "data"


def main():
    sources = json.loads((DATA / "public_tenders.json").read_text(encoding="utf-8"))
    sources += json.loads((DATA / "sources.json").read_text(encoding="utf-8")).values()
    for source in sources:
        path = DATA / source["file"]
        if path.exists():
            continue
        with urlopen(source["url"], timeout=30) as response:
            body = response.read()
        if not body.startswith(b"%PDF-"):
            raise ValueError(f"Nguồn không trả về PDF: {source['url']}")
        path.write_bytes(body)
        print(path.name)


if __name__ == "__main__":
    main()
