import itertools
import re
import subprocess

TENDERS = [
    dict(id="A", name="Trang trí không gian lễ hội", sector="Dịch vụ", deadline="2026-12-28", value=4200, hours=100, capital=700, evidence="HD-01"),
    dict(id="B", name="Chỉnh trang cảnh quan đô thị", sector="Dịch vụ", deadline="2026-12-29", value=6800, hours=180, capital=1200, evidence="HD-02"),
    dict(id="C", name="Cung cấp thiết bị chiếu sáng", sector="Hàng hóa", deadline="2026-12-30", value=3100, hours=80, capital=400, evidence="HS-03"),
    dict(id="D", name="Bảo trì hệ thống chiếu sáng", sector="Dịch vụ", deadline="2026-12-31", value=5600, hours=160, capital=1000, evidence="HD-01"),
]

EVIDENCE = [
    dict(id="HD-01", name="Hợp đồng dịch vụ và biên bản nghiệm thu"),
    dict(id="HD-02", name="Hợp đồng tương tự về cảnh quan"),
    dict(id="HS-03", name="Hồ sơ năng lực cung cấp thiết bị"),
]


def totals(tenders):
    return {key: sum(tender[key] for tender in tenders) for key in ("value", "hours", "capital")}


def choose(tenders, hours, capital):
    def fits(group):
        resources = totals(group)
        return resources["hours"] <= hours and resources["capital"] <= capital

    feasible = (
        group for count in range(len(tenders) + 1)
        for group in itertools.combinations(sorted(tenders, key=lambda t: t["id"]), count)
        if fits(group)
    )

    def ranking(group):
        summary = totals(group)
        return (-summary["value"], summary["hours"], summary["capital"], tuple(t["id"] for t in group))

    best = min(feasible, key=ranking)
    greedy = []
    for tender in sorted(tenders, key=lambda t: (-t["value"], t["id"])):
        if fits([*greedy, tender]):
            greedy.append(tender)
    return {key: dict(ids=sorted(t["id"] for t in group), **totals(group))
            for key, group in (("optimal", best), ("baseline", greedy))}


FIELDS = {
    "security_amount": ("Giá trị bảo đảm dự thầu", r"giá trị bảo đảm dự thầu\s*:\s*(\d[\d., ]*?)\s*(?:VNĐ|VND|đồng)", "VND"),
    "security_days": ("Hiệu lực bảo đảm dự thầu", r"thời gian có hiệu lực của bảo đảm dự thầu\s*:\s*(\d+)\s*ngày", "ngày"),
}


def extract(path):
    raw = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"], capture_output=True, check=True, timeout=20
    ).stdout.decode("utf-8")
    if not raw.strip(" \n\t\f"):
        raise ValueError("PDF chưa có lớp chữ. Hãy dùng bản PDF có thể chọn văn bản.")
    found = {}
    for page, content in enumerate(raw.split("\f"), 1):
        text = " ".join(content.split())
        for key, (label, pattern, unit) in FIELDS.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match and key not in found:
                found[key] = dict(key=key, label=label, unit=unit, page=page, text=match[0],
                                  value=int(re.sub(r"\D", "", match[1])), method="Quy tắc")
    return list(found.values())
