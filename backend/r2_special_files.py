"""Read the explicitly supported BOQ layouts and produce editable bidding documents."""

import io
import json
import re
import unicodedata
from collections import defaultdict
from html import unescape
from statistics import median
from zipfile import ZipFile, BadZipFile

from docx import Document
from fastapi import HTTPException
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from pypdf import PdfReader

from r2_special_goods import history

MAX_BYTES = 8_000_000


def reject(message):
    raise HTTPException(status_code=422, detail=message)


def normalize(value):
    text = unicodedata.normalize("NFD", str(value or "").casefold().replace("đ", "d"))
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


def check_archive(data):
    try:
        with ZipFile(io.BytesIO(data)) as z:
            if (
                sum(m.file_size for m in z.infolist()) > 50_000_000
                or len(z.infolist()) > 2000
            ):
                reject("Tệp có quá nhiều nội dung để đọc.")
    except BadZipFile:
        reject("Tệp Office chưa đúng định dạng.")


def text_from(data, filename):
    ext = filename.lower().rsplit(".", 1)[-1]
    if not data or len(data) > MAX_BYTES:
        reject("Chọn tệp có dữ liệu và nhỏ hơn 8 MB.")
    try:
        if ext == "pdf":
            pdf = PdfReader(io.BytesIO(data))
            if len(pdf.pages) > 200:
                reject("Mỗi lượt xử lý tối đa 200 trang.")
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        elif ext == "docx":
            check_archive(data)
            doc = Document(io.BytesIO(data))
            text = "\n".join(
                [p.text for p in doc.paragraphs]
                + [
                    " ".join(c.text for c in row.cells)
                    for t in doc.tables
                    for row in t.rows
                ]
            )
        elif ext in ("htm", "html", "txt"):
            text = unescape(re.sub(r"<[^>]*>", " ", data.decode("utf-8-sig")))
        else:
            reject("Định dạng hỗ trợ là HTML, TXT, DOCX hoặc PDF có lớp chữ.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            422, "Không đọc được tệp. Kiểm tra định dạng, quyền mở hoặc lớp chữ."
        ) from exc
    if not text.strip():
        reject("Tài liệu chưa có lớp chữ để đối chiếu.")
    return text


def read_boq(data, filename):
    if not data or len(data) > MAX_BYTES:
        reject("Chọn tệp có dữ liệu và nhỏ hơn 8 MB.")
    if filename.lower().endswith(".pdf"):
        text = text_from(data, filename)
        pattern = r"(\d+)\.\s*([\w-]+)\s*·\s*([^\n]+)\s+Lô\s*(\d+)\s*/\s*(\d+)\s+([^/]+?)\s*/\s*Quy cách\s*(\d+)\s*/\s*([^\n]+)"
        rows = [
            dict(
                line=int(n),
                model=m,
                name=name,
                qty=int(q),
                unit=u.strip(),
                pack=int(p),
                standard=s.strip(),
                group=None,
                estimate=0,
                vat=None,
                basis="",
                location=f"Dòng PDF {n}",
            )
            for n, m, name, lot, q, u, p, s in re.findall(pattern, text)
        ]
        if not rows:
            reject("PDF chưa khớp cấu trúc danh mục. Dùng Excel hoặc tải PDF mẫu.")
        return rows
    if not filename.lower().endswith(".xlsx"):
        reject("Danh mục cần là XLSX hoặc PDF có lớp chữ.")
    check_archive(data)
    try:
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        sh = wb.active
        if sh.max_column and sh.max_column > 80:
            reject("Bảng vượt quá 80 cột.")
        it = iter(sh.values)
        names = [normalize(v) for v in next(it)]
        required = {"so luong", "dvt"}
        if not required.issubset(names) or not ({"model", "ten hang"} & set(names)):
            reject("Cần có cột Model hoặc Tên hàng, cùng Số lượng và ĐVT.")
        rows = []
        for n, values in enumerate(it, 2):
            if n > 5001:
                reject("Mỗi lượt nhập tối đa 5.000 dòng.")
            if not any(v is not None for v in values):
                continue
            r = dict(zip(names, values))
            qty = float(r["so luong"] or 0)
            if not 0 < qty <= 1e12:
                reject(f"Số lượng không hợp lệ ở dòng {n}.")
            rows.append(
                dict(
                    line=n - 1,
                    model=str(r.get("model") or "").strip(),
                    name=str(r.get("ten hang") or "").strip(),
                    qty=qty,
                    unit=str(r["dvt"] or ""),
                    pack=r.get("quy cach"),
                    standard=r.get("tieu chuan"),
                    group=str(r.get("nhom thuoc") or ""),
                    estimate=float(r.get("don gia du toan (vnd)") or 0),
                    vat=r.get("vat (%)"),
                    basis=r.get("co so thue") or "",
                    location=f"{sh.title}!{n}",
                )
            )
        wb.close()
        if not rows:
            reject("Bảng chưa có dòng hàng.")
        return rows
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            422, "Không thể đọc bảng. Kiểm tra tiêu đề cột và các giá trị số."
        ) from exc


def match_rows(db, rows, profile):
    products = [
        dict(r)
        for r in db.execute(
            """SELECT p.*,s.quantity stock_qty,s.pack_size stock_pack,s.technical_group stock_group
     FROM demo2_product p LEFT JOIN demo2_stock s ON s.model=p.model AND s.profile=?""",
            (profile,),
        )
    ]
    prices = defaultdict(list)
    for h in history(db):
        if h["net"] is not None:
            prices[h["model"]].append(h["net"])
    for r in rows:
        candidates = (
            [p for p in products if p["model"].casefold() == r["model"].casefold()]
            if r["model"]
            else [p for p in products if normalize(p["name"]) == normalize(r["name"])]
        )

        def score(p):
            sp = json.loads(p["specification"])
            return (
                p["stock_qty"] is not None,
                str(p["stock_group"] or "") == str(r["group"] or ""),
                sp.get("standard") == r["standard"],
                str(p["stock_pack"]) == str(r["pack"]),
            )

        p = max(candidates, key=score) if candidates else None
        group, reason = "Loại", "Không tìm thấy model hoặc tên hàng phù hợp."
        if p:
            spec = json.loads(p["specification"])
            if not p["stock_qty"]:
                reason = "Không có sản phẩm trong kho của hồ sơ đã chọn."
            elif r["group"] and str(r["group"]) != str(p["stock_group"]):
                reason = "Nhóm kỹ thuật yêu cầu khác nhóm của sản phẩm."
            else:
                problems = []
                if (
                    p["name"]
                    and r["name"]
                    and normalize(p["name"]) != normalize(r["name"])
                ):
                    problems.append("tên hoặc hàm lượng khác danh mục")
                if r["unit"] != p["unit"]:
                    problems.append("cần quy đổi đơn vị")
                if r["pack"] is None or str(r["pack"]) != str(p["stock_pack"]):
                    problems.append("quy cách chưa trùng")
                if not r["standard"] or r["standard"] != spec.get("standard"):
                    problems.append("tiêu chuẩn cần đối chiếu")
                if p["stock_group"] and not r["group"]:
                    problems.append("thiếu nhóm kỹ thuật")
                group = "Cần lưu ý" if problems else "Khớp"
                reason = (
                    ", ".join(problems)
                    if problems
                    else "Trùng model, quy cách, đơn vị và tiêu chuẩn trong kho."
                )
            r["model"] = p["model"]
        vals = prices.get(r["model"], []) if p and r["unit"] == p["unit"] else []
        r.update(
            match=group,
            reason=reason,
            reference=round(median(vals), 2) if len(vals) >= 3 else None,
            low=min(vals, default=None),
            samples=len(vals),
            price_note=(
                "Cần căn cứ · dưới 3 mẫu"
                if len(vals) < 3
                else "Cần căn cứ · dải giá vượt 25% trung vị"
                if max(vals) - min(vals) > 0.25 * median(vals)
                else "Trung vị các đơn giá lịch sử cùng model và đơn vị"
            ),
            single_brand=(len({x["brand"] for x in candidates}) == 1),
            base_unit=p["unit"] if p else None,
        )
    return rows


def compliance(invitation, draft):
    offer = normalize(draft)
    source = normalize(invitation)

    def find(text, pattern):
        result = re.search(pattern, text)
        return (
            (int(result.group(1).replace(".", "").replace(",", "")), result.group(0))
            if result
            else (None, "")
        )

    rules = [
        (
            "NL01",
            "Doanh thu",
            r"doanh thu[^<>]{0,65}?toi thieu\s*([\d.,]+)",
            r"doanh thu.{0,70}?([\d]{1,3}(?:[.,]\d{3})+|\d{6,})\s*(?:vnd|dong)",
        ),
        (
            "NL02",
            "Hợp đồng tương tự",
            r"hop dong tuong tu.{0,35}?toi thieu\s*([\d.,]+)",
            r"hop dong tuong tu.{0,60}?([\d]{1,3}(?:[.,]\d{3})+|\d{6,})\s*(?:vnd|dong)",
        ),
        (
            "TC01",
            "Hiệu lực bảo lãnh",
            r"bao lanh.{0,60}?toi thieu\s*(\d+)\s*ngay",
            r"bao lanh.{0,60}?(\d+)\s*ngay",
        ),
    ]
    result = []
    for key, label, a, b in rules:
        required, quote = find(source, a)
        offered, detail = find(offer, b)
        result.append(
            dict(
                id=key,
                label=label,
                status="Cần bổ sung"
                if required is None or offered is None
                else "Đạt"
                if offered >= required
                else "Không đạt",
                source=quote or "Chưa định vị điều kiện",
                reason=detail or "Chưa tìm thấy giá trị trong hồ sơ nháp",
            )
        )
    result.append(
        dict(
            id="KT01",
            label="Thông số và quy cách",
            status="Cần bổ sung",
            source="Đối chiếu phụ lục BOQ từng dòng",
            reason="Mở chức năng khớp danh mục để so tiêu chuẩn và quy cách.",
        )
    )
    result.append(
        dict(
            id="CK",
            label="Chữ ký số",
            status="Không đạt"
            if "chua co chu ky so" in offer or "thieu chu ky" in offer
            else "Cần bổ sung",
            source="Kiểm tra hình thức",
            reason="Hồ sơ tự ghi thiếu chữ ký."
            if "chua co chu ky so" in offer
            else "Cần kiểm tra chữ ký trên bản ký gốc.",
        )
    )
    result.append(
        dict(
            id="BCTC",
            label="Thời hạn báo cáo tài chính",
            status="Không đạt"
            if "bao cao tai chinh het han" in offer
            else "Cần bổ sung",
            source="Minh chứng tài chính",
            reason="Đối chiếu bản ký và kỳ báo cáo.",
        )
    )
    return result


def sheet_bytes(title, headers, rows):
    book = Workbook()
    sh = book.active
    sh.title = title[:31]
    for row in [headers, *rows]:
        sh.append(row)
        # All text is literal data, including values supplied by users.
        for cell in sh[sh.max_row]:
            if cell.data_type == "f":
                cell.data_type = "s"
    sh.freeze_panes = "A2"
    sh.auto_filter.ref = sh.dimensions
    for c in sh[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="314C52")
    for i, label in enumerate(headers, 1):
        sh.column_dimensions[get_column_letter(i)].width = max(
            17, min(48, len(str(label)) + 10)
        )
    stream = io.BytesIO()
    book.save(stream)
    return stream.getvalue()


def template(db, code, profile, kind, filetype):
    from r2_core import TEAM, current_profile

    t = db.execute(
        "SELECT t.*,o.name buyer_name FROM demo2_tender t JOIN demo2_org o ON o.id=t.buyer WHERE code=?",
        (code,),
    ).fetchone()
    p = db.execute(
        "SELECT p.*,o.name org_name FROM demo2_profile p JOIN demo2_org o ON o.id=p.org WHERE p.id=?",
        (profile,),
    ).fetchone()
    if not t or not p:
        raise HTTPException(404, "Gói hoặc hồ sơ đội chưa có dữ liệu.")
    if profile == TEAM:
        p = dict(p) | current_profile(db)
    rows = [
        ["Mã hồ sơ", code + "/01"],
        ["Tên gói", t["title"]],
        ["Chủ đầu tư", t["buyer_name"]],
        ["Nhà thầu", p["org_name"]],
        ["Nguồn", f"Hồ sơ {profile} · lô mô phỏng 26/12/2026"],
    ]
    if kind == "don":
        title = "Đơn dự thầu"
        rows.extend(
            [
                ["Doanh thu", p["revenue"]],
                ["Giá chào", "[Điền giá sau duyệt]"],
                ["Đại diện ký", "[Chờ xác nhận]"],
            ]
        )
    elif kind == "nhan-su":
        title = "Nhân sự chủ chốt"
        rows.extend(
            [
                ["Người phụ trách", "[Chờ bổ sung họ tên]"],
                ["Vai trò, chứng chỉ", "[Chờ minh chứng]"],
            ]
        )
    else:
        title = "Danh mục thiết bị"
        rows.extend(
            [
                [r[0], f"{r[1]} · {r[2]} {r[3]} trong kho"]
                for r in db.execute(
                    """SELECT p.model,p.name,s.quantity,p.unit FROM demo2_stock s JOIN demo2_product p USING(model)
          WHERE s.profile=? AND p.sector=? ORDER BY p.model""",
                    (profile, t["sector"]),
                )
            ]
        )
    headers = ["Trường", "Nội dung"]
    if filetype == "xlsx":
        return sheet_bytes(title, headers, rows)
    doc = Document()
    doc.add_heading(title, 0)
    doc.add_paragraph(
        "Bản nháp mô phỏng · Kiểm tra biểu mẫu áp dụng và hồ sơ gốc trước khi ký."
    )
    table = doc.add_table(rows=0, cols=2)
    table.style = "Light Shading Accent 1"
    for key, value in rows:
        a, b = table.add_row().cells
        a.text = str(key)
        b.text = str(value)
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()
