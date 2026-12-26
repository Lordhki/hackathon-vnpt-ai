"""Read explicitly labeled fields from a saved award decision's text layer."""

import re
import subprocess
import unicodedata
from functools import lru_cache


FIELDS = {
    "tên công trình": "project",
    "địa điểm": "location",
    "chủ đầu tư": "investor",
    "nguồn vốn": "funding",
    "đơn vị trúng thầu": "winner",
    "tên đơn vị trúng thầu": "winner",
    "nhà thầu trúng thầu": "winner",
    "giá trúng thầu": "price",
    "giá trúng thầu (giá chỉ định thầu)": "price",
    "thời gian thực hiện hợp đồng": "duration",
    "hình thức thực hiện hợp đồng": "contract",
    "loại hợp đồng": "contract",
}
NUMBERED_FIELD = re.compile(r"(?m)^[ \t]*\d{1,2}[.)][ \t]+([^:\n]{2,70}):[ \t]*")
END_OF_FIELD = re.compile(r"(?mi)^[ \t]*(?:Địa chỉ\s*:|Điều\s+\d+[.:])")
DONG = re.compile(r"^(\d{1,3}(?:\.\d{3})+|\d+)\s*(?:đồng|VNĐ|VND)(?=\W|$)", re.IGNORECASE)


@lru_cache(maxsize=64)
def decision_fields(path, modified_ns, size):
    try:
        text = subprocess.run(
            ["pdftotext", "-f", "1", "-l", "6", "-layout", "-enc", "UTF-8", str(path), "-"],
            capture_output=True, check=True, timeout=4,
        ).stdout.decode("utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return []

    fields = {}
    ambiguous = set()
    for number, page in enumerate(unicodedata.normalize("NFC", text).split("\f"), 1):
        matches = list(NUMBERED_FIELD.finditer(page))
        for index, match in enumerate(matches):
            key = FIELDS.get(match[1].strip().casefold())
            if key is None:
                continue
            end = matches[index + 1].start() if index + 1 < len(matches) else len(page)
            body = END_OF_FIELD.split(page[match.end():end], maxsplit=1)[0]
            value = " ".join(body.split()).rstrip(".;")
            if key == "price":
                money = DONG.match(value)
                value = int(money[1].replace(".", "")) if money and len(money[1]) <= 23 else None
            elif not value or len(value) > 320:
                continue
            if value is None:
                continue
            if key in fields:
                ambiguous.add(key)
            fields[key] = {"key": key, "value": value, "page": number}
    return [field for key, field in fields.items() if key not in ambiguous]
