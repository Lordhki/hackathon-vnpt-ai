"""Read every saved tender file once and keep its text by page in SQLite."""

import argparse
import shutil
import time
from datetime import date, datetime

from bid_workspace import (UNREADABLE, VIETNAM, assess, deadline, needs_ocr, opening_status, profile, read_saved,
                           save_parts, stored_parts)
from procurement import DATA, DB, catalog_db, collection_file, list_notices, notice_detail

OCR_TIMEOUT = 60
COLUMNS = ("Mã", "Đóng thầu", "Doanh thu", "Hợp đồng", "Nhân sự", "Bảo đảm", "Kỹ thuật", "Tài liệu")


def read_files(again):
    """Store the text of each file. A file with pages left to recognize is opened again on every run."""
    with catalog_db() as conn:
        files = [row["file_path"] for row in conn.execute(
            "SELECT DISTINCT file_path FROM procurement_material WHERE file_path IS NOT NULL ORDER BY file_path")]
    pages, failed = [], []
    for number, file_path in enumerate(files, 1):
        print(f"\rĐang đọc tệp {number}/{len(files)}", end="", flush=True)
        parts = stored_parts(file_path)
        if again or not parts or any(map(needs_ocr, parts)):
            path = collection_file(DATA, file_path)
            try:
                if path is None:
                    raise FileNotFoundError(file_path)
                stat = path.stat()
                parts = read_saved(path, stat.st_mtime_ns, stat.st_size, ocr_pages=None, ocr_timeout=OCR_TIMEOUT)
            except UNREADABLE as error:
                failed.append(f"{file_path} ({type(error).__name__})")
                continue
            with catalog_db() as conn:
                save_parts(conn, file_path, parts)
        pages.extend(part for part in parts if part.page is not None)
    print()
    return len(files), pages, failed


def saved_notices():
    offset, total = 0, 1
    while offset < total:
        page = list_notices(100, offset, sort="closing", saved_only=True)
        yield from page["items"]
        offset, total = offset + 100, page["total"]


def finding(requirement):
    if requirement["minimum"] is not None:
        return "có số"
    return {"missing_source": "thiếu", "not_required": "không cần"}.get(requirement["state"], "có câu")


def report(open_on):
    """Print what the analysis finds in each tender still open on the given day."""
    team, results = profile(), []
    for item in saved_notices():
        notice = notice_detail(item["code"], item["version"], saved_only=True)
        results.append((notice, assess(notice, team)))
    rows = [(notice, analysis) for notice, analysis in results
            if opening_status(notice) == "open" and deadline(notice).astimezone(VIETNAM).date() >= open_on]
    readable = sum(any(row["sources"] for row in analysis["requirements"]) for _, analysis in rows)
    print(f"\n{len(results)} gói có tài liệu, trong đó {sum(not notice['has_award'] for notice, _ in results)} gói chưa có kết quả.")
    print(f"Còn nhận hồ sơ ngày {open_on:%d/%m/%Y}: {len(rows)} gói, {readable} gói đọc được điều kiện.")
    if not rows:
        return
    layout = "{:<14}{:<12}" + "{:<11}" * (len(COLUMNS) - 2)
    print(layout.format(*COLUMNS).rstrip())
    for notice, analysis in rows:
        closes = deadline(notice).astimezone(VIETNAM)
        print(layout.format(notice["code"], f"{closes:%d/%m/%Y}", *map(finding, analysis["requirements"])).rstrip())
        for note in analysis["notes"]:
            print("  -", note)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--again", action="store_true", help="Đọc lại cả những tệp đã lưu đủ chữ")
    cli.add_argument("--open-on", type=date.fromisoformat, default=datetime.now(VIETNAM).date(), metavar="YYYY-MM-DD",
                     help="Báo cáo các gói còn nhận hồ sơ vào ngày này, mặc định là hôm nay")
    args = cli.parse_args()
    started = time.perf_counter()
    count, pages, failed = read_files(args.again)
    unread = sum(map(needs_ocr, pages))
    recognized = sum(part.method == "ocr" for part in pages)
    print(f"{count} tệp, {len(pages)} trang: {len(pages) - recognized - unread} trang có sẵn chữ, "
          f"{recognized} trang OCR, {unread} trang cần OCR. Mất {time.perf_counter() - started:.1f} giây.")
    if unread and not (shutil.which("pdftoppm") and shutil.which("tesseract")):
        print("Máy chưa có pdftoppm hoặc tesseract nên chưa OCR được. Cách cài có trong README.")
    for item in failed:
        print("Không đọc được:", item)
    report(args.open_on)
    print(f"\nChữ đã lưu trong {DB}.")


if __name__ == "__main__":
    main()
