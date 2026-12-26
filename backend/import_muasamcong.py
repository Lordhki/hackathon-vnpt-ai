"""Import public bid notices from the e-GP search service into BidSphere."""
import argparse
import json
import math
import re
import ssl
import sys
import time
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from http.client import IncompleteRead, RemoteDisconnected
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from procurement import DB, EGP_SOURCE, catalog_db, save_notice

PORTAL = f"https://{EGP_SOURCE}"
SEARCH = f"{PORTAL}/o/egp-portal-home/services/smart/search"
PAGE_SIZE = 5
VIETNAM = ZoneInfo("Asia/Ho_Chi_Minh")
# e-GP can select a legacy DHE group. Offer modern ECDHE suites for TLS 1.2.
TLS = ssl.create_default_context()
TLS.set_ciphers("ECDHE+AESGCM")
NOTICE_CODE = re.compile(r"IB\d{10}")
VERSION = re.compile(r"\d{1,4}")
SECTORS = {"HH": "Hàng hóa", "XL": "Xây lắp", "TV": "Tư vấn", "PTV": "Phi tư vấn"}
BID_FORMS = {
    "DTRR": "Đấu thầu rộng rãi",
    "DTHC": "Đấu thầu hạn chế",
    "CDTRG": "Chỉ định thầu rút gọn",
    "CHCT": "Chào hàng cạnh tranh",
    "CGTTRG": "Chào giá trực tuyến rút gọn",
}


def search_request(keyword, page_number):
    fields = ["notifyNo", "bidName"] if keyword else ["publicDate^10"]
    query = {
        "index": "es-contractor-selection",
        "keyWord": keyword,
        "matchType": "exact" if keyword else "all-1",
        "matchFields": fields,
        "filters": [
            {"fieldName": "type", "searchType": "in", "fieldValues": ["es-notify-contractor"]},
            {"fieldName": "caseKHKQ", "searchType": "not_in", "fieldValues": ["1"]},
        ],
    }
    payload = [{
        "pageSize": PAGE_SIZE, "pageNumber": page_number,
        "sortBy": "publicDate", "sortType": "DESC", "query": [query],
    }]
    return Request(SEARCH, json.dumps(payload).encode(), {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "BidSphere/1.0 (public procurement catalog importer)",
    }, method="POST")


def retry_after(value):
    if not value:
        return 0
    try:
        return max(0, int(value))
    except ValueError:
        try:
            timestamp = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            return 0
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        return max(0, (timestamp - datetime.now(timezone.utc)).total_seconds())


def fetch_page(keyword, page_number, delay):
    request = search_request(keyword, page_number)
    for attempt in range(3):
        try:
            with urlopen(request, timeout=20, context=TLS) as response:
                result = json.load(response)
            page = result.get("page") if isinstance(result, dict) else None
            if (not isinstance(page, dict) or not isinstance(page.get("content"), list)
                    or not isinstance(page.get("totalPages"), int)):
                raise ValueError("e-GP trả JSON không đúng cấu trúc trang tìm kiếm.")
            if page.get("currentPage") != page_number:
                raise ValueError("e-GP trả sai số trang yêu cầu.")
            return page
        except HTTPError as error:
            if error.code not in (429, 502, 503, 504) or attempt == 2:
                raise
            wait = max(delay, 15 * (2 ** attempt), retry_after(error.headers.get("Retry-After")))
            if wait > 120:
                raise RuntimeError(f"e-GP yêu cầu chờ {math.ceil(wait)} giây. Đã dừng lần nhập.") from error
            print(f"e-GP trả HTTP {error.code}. Thử lại sau {math.ceil(wait)} giây.", file=sys.stderr, flush=True)
            time.sleep(wait)
        except (URLError, TimeoutError, IncompleteRead, RemoteDisconnected) as error:
            if isinstance(getattr(error, "reason", None), ssl.SSLError):
                raise
            if attempt == 2:
                raise RuntimeError(f"Trang {page_number + 1} chưa nhận được đầy đủ sau 3 lần thử: {error}") from error
            wait = max(delay, 15 * (2 ** attempt))
            print(f"Trang {page_number + 1}: {type(error).__name__}, thử lại sau {math.ceil(wait)} giây.",
                  file=sys.stderr, flush=True)
            time.sleep(wait)


def first_text(value):
    values = value if isinstance(value, list) else [value]
    return next((part.strip() for part in values if isinstance(part, str) and part.strip()), None)


def local_time(value):
    if not isinstance(value, str):
        return None
    try:
        if len(value) == 10:
            return date.fromisoformat(value).isoformat()
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(VIETNAM)
    return parsed.isoformat()


def detail_url(row, code):
    if not first_text(row.get("notifyId")):
        return None
    params = {
        "_egpportalcontractorselectionv2_WAR_egpportalcontractorselectionv2_render": "detail-v2",
        "p_p_id": "egpportalcontractorselectionv2_WAR_egpportalcontractorselectionv2",
        "p_p_lifecycle": "0",
        "id": row.get("id") or row["notifyId"],
        "notifyId": row["notifyId"],
        "notifyNo": code,
        "type": "es-notify-contractor",
        "step": "tbmt",
    }
    for key in ("bidMode", "bidForm", "processApply", "stepCode", "planNo",
                "inputResultId", "bidOpenId", "isInternet", "caseKHKQ"):
        if row.get(key) is not None:
            params[key] = row[key]
    return f"{PORTAL}/web/guest/contractor-selection?{urlencode(params)}"


def normalize(row):
    if not isinstance(row, dict) or row.get("type") != "es-notify-contractor":
        return None
    code = first_text(row.get("notifyNo"))
    version = first_text(row.get("notifyVersion"))
    name = first_text(row.get("bidName"))
    published = local_time(row.get("publicDate"))
    if not code or not NOTICE_CODE.fullmatch(code) or not name or not published:
        return None
    if not version or not VERSION.fullmatch(version):
        return None

    locations = row.get("locations") or []
    provinces = dict.fromkeys(first_text(location.get("provName"))
                              for location in locations if isinstance(location, dict))
    provinces.pop(None, None)
    prices = row.get("bidPrice")
    price = prices[0] if isinstance(prices, list) and len(prices) == 1 else prices
    if type(price) not in (int, float) or not math.isfinite(price) or price < 0:
        price = None
    currency = first_text(row.get("bidPriceUnit")) or first_text(row.get("currency"))
    if not currency and price is not None and row.get("isDomestic") == 1:
        currency = "VND"

    # e-GP search often includes the investor alone. Preserve its role as supplied.
    award_date = local_time(row.get("publicDateKqlcnt"))
    mode = row.get("isInternet")
    raw = {
        "egp": row,
        "closeDate": local_time(row.get("bidCloseDate")),
        "provinceName": ", ".join(provinces) or None,
        "procuringEntityName": first_text(row.get("procuringEntityName")),
        "investorName": first_text(row.get("investorName")),
        "price": price, "priceUnit": currency,
        "bidFormName": BID_FORMS.get(first_text(row.get("bidForm"))),
        "isInternet": int(mode) if mode in (0, 1) else None,
        "hasAward": 1 if award_date else None,
        "awardPublishedAt": award_date,
    }
    sector = first_text(row.get("bidField")) or first_text(row.get("investField"))
    return {
        "code": code, "version": version.zfill(2), "name": name,
        "sector": SECTORS.get(sector, "Chưa rõ"),
        "published_on": published[:10], "source_url": detail_url(row, code), "raw": raw,
    }


def merge_missing(previous, incoming):
    result = dict(previous)
    for key, value in incoming.items():
        old = result.get(key)
        if isinstance(old, dict) and isinstance(value, dict):
            result[key] = merge_missing(old, value)
        elif (old is None or old == "" or old == [] or old == {}) and value is not None:
            result[key] = value
    return result


def collect(args):
    seen = set()
    created = enriched = unchanged = 0
    for page_number in range(args.max_pages):
        if page_number:
            time.sleep(args.delay)
        page = fetch_page(args.keyword, page_number, args.delay)
        records = []
        page_dates = []
        for row in page["content"]:
            if isinstance(row, dict):
                published = local_time(row.get("publicDate"))
                if published:
                    page_dates.append(published[:10])
            item = normalize(row)
            if not item or not args.since <= item["published_on"] <= args.until:
                continue
            if NOTICE_CODE.fullmatch(args.keyword) and item["code"] != args.keyword:
                continue
            key = (item["code"], item["version"])
            if key in seen:
                continue
            seen.add(key)
            records.append(item)
            if len(seen) >= args.limit:
                break
        if records:
            with catalog_db() as conn:
                for item in records:
                    existing = conn.execute(
                        """SELECT catalog_json, source_url FROM procurement_notices
                           WHERE source=? AND code=? AND version=?""",
                        (EGP_SOURCE, item["code"], item["version"]),
                    ).fetchone()
                    if existing is None:
                        save_notice(conn, item, item["version"], source=EGP_SOURCE)
                        created += 1
                        continue
                    old = json.loads(existing["catalog_json"])
                    enriched_data = merge_missing(old, item["raw"])
                    if enriched_data == old and (existing["source_url"] or not item["source_url"]):
                        unchanged += 1
                        continue
                    # Keep the stored notice and update only the fields recovered from this source.
                    conn.execute(
                        """UPDATE procurement_notices SET catalog_json=?, source_url=COALESCE(NULLIF(source_url,''), ?),
                           collected_at=CURRENT_TIMESTAMP WHERE source=? AND code=? AND version=?""",
                        (json.dumps(enriched_data, ensure_ascii=False, separators=(",", ":")),
                         item["source_url"], EGP_SOURCE, item["code"], item["version"]),
                    )
                    enriched += 1
        print(f"Trang {page_number + 1}: {created} mới, {enriched} bổ sung, {unchanged} giữ nguyên.", flush=True)
        past_window = len(page_dates) == len(page["content"]) and page_dates and max(page_dates) < args.since
        if len(seen) >= args.limit or not page["content"] or page_number + 1 >= page["totalPages"] or past_window:
            break
    print(f"Kết quả: {created} mới, {enriched} bổ sung, {unchanged} giữ nguyên.", flush=True)
    return len(seen)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keyword", type=str.strip, default="", help="Cụm từ trong tên gói hoặc mã IB chính xác")
    parser.add_argument("--limit", type=int, default=20, help="Số phiên bản tối đa mỗi lần chạy, mặc định 20")
    parser.add_argument("--max-pages", type=int, default=15, help="Số trang tối đa, mặc định 15")
    parser.add_argument("--delay", type=float, default=4, help="Giây nghỉ giữa các trang, tối thiểu 3")
    parser.add_argument("--since", type=date.fromisoformat, default=date.min)
    parser.add_argument("--until", type=date.fromisoformat, default=datetime.now(VIETNAM).date())
    args = parser.parse_args()
    if args.limit < 1 or args.max_pages < 1:
        parser.error("--limit và --max-pages phải lớn hơn 0")
    if not math.isfinite(args.delay) or args.delay < 3:
        parser.error("--delay phải từ 3 giây trở lên")
    if args.since > args.until:
        parser.error("--since phải trước hoặc bằng --until")
    if NOTICE_CODE.fullmatch(args.keyword.upper()):
        args.keyword = args.keyword.upper()
    args.since = args.since.isoformat()
    args.until = args.until.isoformat()
    return args


def main():
    args = parse_args()
    try:
        count = collect(args)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Đã dừng lần nhập: {error}", file=sys.stderr)
        return 1
    print(f"Đã đối chiếu {count} phiên bản trong {DB}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
