"""Read cited clauses and compare literal amounts in the synthetic HSMT format."""

import re
from decimal import Decimal
from html.parser import HTMLParser

LABELS = ("other", "revenue", "similar_contract", "guarantee_days")
ANCHOR_LABELS = {
    "NL01": "revenue",
    "NL02": "similar_contract",
    "TC01": "guarantee_days",
}
NUMBER_UNIT = re.compile(
    r"(?<![\w.,])([0-9]+(?:[.,][0-9]+)*)\s*(tỷ đồng|triệu đồng|đồng|VND|ngày)\b",
    re.IGNORECASE,
)


class ClauseParser(HTMLParser):
    """Read visible text for every anchored list item before the large BOQ annex."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.anchor = None
        self.clauses = {}

    def handle_starttag(self, tag, attrs):
        if tag == "li":
            self.anchor = dict(attrs).get("id")
            if self.anchor:
                self.clauses[self.anchor] = ""

    def handle_data(self, text):
        if self.anchor:
            self.clauses[self.anchor] += text

    def handle_endtag(self, tag):
        if tag == "li":
            self.anchor = None


def clause_texts(html):
    parser = ClauseParser()
    parser.feed(html.partition('<h2 id="BOQ">')[0])
    return {key: val.strip() for key, val in parser.clauses.items() if val.strip()}


def without_id(text):
    return re.sub(r"^[A-Z]{2}[0-9]{2}\s*·\s*", "", text)


def extract_value(label, text):
    """Abstain on missing, ambiguous or wrong-unit numbers."""
    if label == "other":
        return None
    hits = NUMBER_UNIT.findall(text)
    if len(hits) != 1:
        return None
    number, unit = hits[0]
    unit = unit.lower()
    if (label == "guarantee_days") != (unit == "ngày"):
        return None
    if unit in ("triệu đồng", "tỷ đồng"):
        if not re.fullmatch(r"[0-9]+(?:[.,][0-9]{1,2})?", number):
            return None
        scale = 1_000_000 if unit == "triệu đồng" else 1_000_000_000
        value = int(Decimal(number.replace(",", ".")) * scale)
    else:
        if not re.fullmatch(r"[0-9]+|[0-9]{1,3}(?:[.,][0-9]{3})+", number):
            return None
        value = int(number.replace(".", "").replace(",", ""))
    return {
        "field": label,
        "amount": value,
        "unit": "ngày" if unit == "ngày" else "VND",
    }


def rule_label(text):
    lower = text.lower()
    for key, field in (
        ("doanh thu", "revenue"),
        ("hợp đồng tương tự", "similar_contract"),
        ("hiệu lực bảo lãnh", "guarantee_days"),
    ):
        if key in lower:
            return field
    return "other"
