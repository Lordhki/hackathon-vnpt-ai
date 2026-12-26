"""Import a small recent sample using the user-authorized DauThau.bid MCP."""

import argparse
import asyncio
import hashlib
import json
import re
import ssl
import sys
import time
import webbrowser
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from queue import Queue
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

import httpx
from mcp import ClientSession
from mcp.client.auth import OAuthClientProvider
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.auth import OAuthClientMetadata

from procurement import (DATA, HAS_TEXT, OFFICIAL_HOSTS, SOURCE, VISIBLE_NOTICE, VISIBLE_SOURCES, catalog_db, complete_notice,
                         queue_notices, queued_notices, save_material, save_notice, valid_url)

URL = "https://dauthau.bid/mcp"
VIETNAM = ZoneInfo("Asia/Ho_Chi_Minh")
FIELDS = {"HH": "Hàng hóa", "XL": "Xây lắp", "TV": "Tư vấn", "PTV": "Phi tư vấn"}
CODE = re.compile(r"(?:IB|DC)\d{8,14}")
NOTICE_ROW = "n.code, n.version, n.name, n.sector, n.published_on, n.source_url, n.catalog_json"
MAX_FILE_BYTES = 12 * 1024 * 1024
HEADERS = {"User-Agent": "BidSphere research importer/1.0"}
FILE_TYPES = {".pdf": b"%PDF-", ".docx": b"PK\x03\x04", ".xlsx": b"PK\x03\x04"}


class ImportErrorFromSource(Exception):
    pass


class ImportQuotaError(ImportErrorFromSource):
    pass


class ImportRateError(ImportErrorFromSource):
    pass


def source_error(value):
    message = json.dumps(value, ensure_ascii=False).lower()
    if any(indicator in message for indicator in ("monthly_limit", "hết lượt", "hạn mức tháng")):
        return ImportQuotaError("Đã hết lượt theo kỳ. Các gói chờ được giữ lại.")
    if any(indicator in message for indicator in ("key_rate_limit", "lượt/giây", "quá nhanh", "rate limit")):
        return ImportRateError("Nguồn yêu cầu giãn nhịp gọi.")
    if any(indicator in message for indicator in ("insufficient_scope", "vip_required", "unauthorized")):
        return ImportQuotaError("Quyền hoặc gói tài khoản chưa cho phép tiếp tục.")
    return ImportErrorFromSource("Nguồn chưa trả được dữ liệu cho yêu cầu này.")


def file_client():
    tls = ssl.create_default_context()
    # e-GP can select a legacy DHE group. Offer modern ECDHE suites for TLS 1.2.
    tls.set_ciphers("ECDHE+AESGCM")
    return httpx.AsyncClient(verify=tls, timeout=25, headers=HEADERS, follow_redirects=False)


class MemoryAuth:
    tokens = None
    client = None

    async def get_tokens(self):
        return self.tokens

    async def set_tokens(self, tokens):
        self.tokens = tokens

    async def get_client_info(self):
        return self.client

    async def set_client_info(self, client):
        self.client = client


async def authorized_import(args):
    callbacks = Queue()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            address = urlsplit(self.path)
            params = parse_qs(address.query)
            if address.path != "/callback" or "state" not in params or not {"code", "error"} & params.keys():
                self.send_error(400)
                return
            callbacks.put(params)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write("Đã nhận phản hồi. Kiểm tra kết quả trong terminal.".encode())

        def log_message(self, *args):
            pass

    async def authorize(link):
        if valid_url(link, {SOURCE}) is None:
            raise ImportErrorFromSource("Địa chỉ đăng nhập không thuộc DauThau.bid.")
        if not await asyncio.to_thread(webbrowser.open, link):
            print(f"Mở liên kết đăng nhập trong trình duyệt: {link}", flush=True)
        else:
            print("Đang chờ đăng nhập và cấp quyền đọc trên DauThau.bid.", flush=True)

    async def callback():
        params = await asyncio.to_thread(callbacks.get, True, 240)
        if "error" in params:
            raise ImportErrorFromSource("DauThau.bid chưa cấp quyền đọc.")
        return params["code"][0], params["state"][0]

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            auth = OAuthClientProvider(
                URL, OAuthClientMetadata(
                    client_name="BidSphere",
                    redirect_uris=[f"http://127.0.0.1:{server.server_port}/callback"],
                    grant_types=["authorization_code"],
                    response_types=["code"],
                    token_endpoint_auth_method="none",
                    scope="data:read",
                ), MemoryAuth(), authorize, callback, timeout=250,
            )
            async with httpx.AsyncClient(auth=auth, timeout=30, headers=HEADERS) as client:
                async with streamable_http_client(URL, http_client=client) as (read, write, _):
                    async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=30)) as session:
                        await session.initialize()
                        await collect(session, args)
        finally:
            server.shutdown()
            worker.join()


def payload(result):
    value = result.structuredContent
    if value is None and len(result.content) == 1 and result.content[0].type == "text":
        try:
            value = json.loads(result.content[0].text)
        except ValueError:
            if result.isError:
                raise source_error(result.content[0].text) from None
    if result.isError or not isinstance(value, dict) or value.get("error"):
        raise source_error(value)
    return value


def date_from_source(value):
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return parsed.astimezone(VIETNAM).date() if parsed.tzinfo else parsed.date()
        except ValueError:
            try:
                return datetime.strptime(value, "%d/%m/%Y").date()
            except ValueError:
                pass
    return None


def candidate(row, sector, until):
    code, name = row.get("code"), row.get("name") or row.get("bidName")
    published = next((parsed for key in ("publicDate", "publishedAt", "publishDate", "ngayDang", "publishedDate",
                                        "publicDateTime", "public_date")
                      if (parsed := date_from_source(row.get(key))) is not None), None)
    if not isinstance(code, str) or not CODE.fullmatch(code) or not isinstance(name, str) or not name.strip():
        return None
    if published is None or published > until:
        return None
    return {"code": code, "name": name.strip(), "sector": sector, "published_on": published.isoformat(),
            "source_url": valid_url(row.get("url"), {SOURCE, *OFFICIAL_HOSTS}), "raw": row}


def chosen_notices(conn, codes):
    """Latest catalogued version of each code, in the order given."""
    latest = {row["code"]: row for row in conn.execute(
        f"""SELECT {NOTICE_ROW} FROM procurement_notices n
            WHERE {VISIBLE_NOTICE} AND n.code IN (SELECT value FROM json_each(?)) ORDER BY n.version""",
        (*VISIBLE_SOURCES, json.dumps(codes)),
    )}
    for code in codes:
        if code not in latest:
            print(f"{code}: chưa có trong danh mục. Chạy import_muasamcong.py --keyword {code} trước.", flush=True)
    return [latest[code] for code in codes if code in latest]


async def collect(session, args):
    tools = {tool.name: tool.inputSchema for tool in (await session.list_tools()).tools}
    for name in ("tim_kiem", "noi_dung_hsmt"):
        if name not in tools and (name != "tim_kiem" or not (args.code or args.resume or args.missing_documents)):
            raise ImportErrorFromSource(f"DauThau.bid chưa cấp công cụ {name}.")

    last_call = 0.0

    async def read_tool(name, params):
        nonlocal last_call
        for attempt in range(2):
            await asyncio.sleep(max(0, 1.1 - (time.monotonic() - last_call)))
            last_call = time.monotonic()
            try:
                return payload(await session.call_tool(name, params))
            except ImportRateError:
                if attempt:
                    raise
                await asyncio.sleep(10)

    if args.code or args.missing_documents:
        with catalog_db() as conn:
            rows = chosen_notices(conn, args.code) if args.code else conn.execute(
                f"""SELECT {NOTICE_ROW}
                    FROM procurement_notices n WHERE {VISIBLE_NOTICE} AND n.published_on <= ?
                    AND NOT EXISTS (
                        SELECT 1 FROM procurement_material m
                        WHERE (m.source, m.code, m.version) = (n.source, n.code, n.version)
                        AND (m.file_path IS NOT NULL OR ({HAS_TEXT}))
                    )
                    ORDER BY n.published_on DESC, n.code, n.version LIMIT ?""",
                (*VISIBLE_SOURCES, args.until.isoformat(), args.limit),
            ).fetchall()
        selected = []
        for row in rows:
            item = dict(row)
            item["raw"] = json.loads(item.pop("catalog_json"))
            selected.append(item)
    else:
        if not args.resume:
            await discover(tools["tim_kiem"], read_tool, args)
        with catalog_db() as conn:
            pending = queued_notices(conn)
        selected = [item for item in pending if item["published_on"] <= args.until.isoformat()][:args.limit]
    succeeded = 0
    async with file_client() as files:
        for item in selected:
            code = item["code"]
            try:
                await import_notice(item, read_tool, files)
            except (ImportQuotaError, ImportRateError):
                raise
            except ImportErrorFromSource as exc:
                print(f"{code}: {exc}", flush=True)
            else:
                if not args.missing_documents:
                    with catalog_db() as conn:
                        complete_notice(conn, code)
                succeeded += 1
    print(f"Đã nhập {succeeded}/{len(selected)} gói được chọn trong đợt này.", flush=True)


async def discover(tool_schema, read_tool, args):
    schema = tool_schema.get("properties", {})
    if "linh_vuc" not in schema:
        raise ImportErrorFromSource("Công cụ tìm kiếm chưa cung cấp bộ lọc lĩnh vực.")
    search = {"loai": "thong-bao-moi-thau"}
    values = schema.get("sap_xep", {}).get("enum", [])
    if "newest" in values or ("sap_xep" in schema and not values):
        search["sap_xep"] = "newest"
    groups = []
    try:
        for field, sector in FIELDS.items():
            result = await read_tool("tim_kiem", {**search, "linh_vuc": field})
            rows = result.get("items")
            if not isinstance(rows, list):
                raise ImportErrorFromSource("Công cụ tìm kiếm chưa trả danh sách items.")
            items = [item for row in rows if isinstance(row, dict)
                     and (item := candidate(row, sector, args.until))]
            groups.append(sorted(items, key=lambda item: item["published_on"], reverse=True)[:args.per_field])
            print(f"{sector}: {len(groups[-1])}/{len(rows)} mã phù hợp.", flush=True)
    finally:
        with catalog_db() as conn:
            queue_notices(conn, [group[index] for index in range(args.per_field) for group in groups
                                if index < len(group)])


async def import_notice(item, read_tool, files):
    code = item["code"]
    manifest = await read_tool("noi_dung_hsmt", {"ma": code})
    notice = manifest.get("goiThau") or {}
    if not isinstance(notice, dict):
        raise ImportErrorFromSource("Mục lục trả thông tin gói không hợp lệ.")
    returned = notice.get("ma") or notice.get("maTBMT") or notice.get("code")
    if returned and returned != code:
        raise ImportErrorFromSource("Mục lục trả mã gói khác yêu cầu.")
    raw_version = str(notice.get("phienBan", item["raw"].get("noticeVersion", "")))
    version = raw_version.zfill(2) if re.fullmatch(r"[0-9]{1,6}", raw_version) else "unknown"
    if item.get("version") not in (None, version):
        raise ImportErrorFromSource("Mục lục không khớp phiên bản đang thiếu.")
    item["source_url"] = valid_url(notice.get("url"), {SOURCE, *OFFICIAL_HOSTS}) or item["source_url"]
    with catalog_db() as conn:
        save_notice(conn, item, version, manifest)

    webform = manifest.get("webform")
    sections = (webform.get("phan") or []) if isinstance(webform, dict) else []
    for part in sections:
        if not isinstance(part, dict):
            continue
        key = part.get("phan")
        if not isinstance(key, str) or not key or len(key) > 150:
            continue
        title = part.get("chuong")
        if not isinstance(title, str):
            title = key
        if not re.search(r"chương\s+(II|III|V|2|3|5)\b|tiêu chuẩn đánh giá|yêu cầu.*(kỹ thuật|hợp đồng tương tự)", title, re.I):
            continue
        pages = part.get("tongTrang")
        count = min(pages, 8) if isinstance(pages, int) and pages >= 1 else 1
        for page in range(1, count + 1):
            data = await read_tool("noi_dung_hsmt", {"ma": code, "phan": key, "trang": page})
            returned_notice = data.get("goiThau")
            if isinstance(returned_notice, dict) and returned_notice.get("phienBan") is not None:
                if str(returned_notice["phienBan"]).zfill(2) != version and version != "unknown":
                    raise ImportErrorFromSource("Phiên bản hồ sơ thay đổi trong lúc tải.")
            with catalog_db() as conn:
                save_material(conn, code, version, f"section:{key}:{page}", title, content=data)

    fetched = 0
    for attachment in manifest.get("tep") or []:
        if not isinstance(attachment, dict):
            continue
        label = attachment.get("ten")
        url = valid_url(attachment.get("link"), OFFICIAL_HOSTS)
        if not isinstance(label, str) or not label.strip():
            continue
        key = "attachment:" + hashlib.sha256(f"{label}:{url}".encode()).hexdigest()
        path = digest = None
        suffix = Path(label).suffix.lower()
        if url and suffix in FILE_TYPES and fetched < 3:
            fetched += 1
            try:
                path, digest = await download(files, url, suffix)
            except (httpx.HTTPError, ValueError):
                print(f"{code}: một tệp nguồn chưa tải được.", flush=True)
        with catalog_db() as conn:
            save_material(conn, code, version, key, label, url=url, path=path, digest=digest)
    print(f"{code}: đã lưu mục lục và tài liệu đọc được.", flush=True)


async def download(client, url, suffix):
    if valid_url(url, OFFICIAL_HOSTS) is None or suffix not in FILE_TYPES:
        raise ValueError("Địa chỉ hoặc định dạng tệp ngoài phạm vi hỗ trợ")
    path = DATA / "collections"
    path.mkdir(parents=True, exist_ok=True)
    checksum = hashlib.sha256()
    with TemporaryDirectory(dir=path, prefix=".download-") as staging:
        temporary = Path(staging) / "content"
        with temporary.open("w+b") as temp:
            async with client.stream("GET", url) as response:
                response.raise_for_status()
                total = 0
                async for chunk in response.aiter_bytes(65536):
                    total += len(chunk)
                    if total > MAX_FILE_BYTES:
                        raise ValueError("Tệp vượt giới hạn kích thước")
                    checksum.update(chunk)
                    temp.write(chunk)
            temp.seek(0)
            if temp.read(len(FILE_TYPES[suffix])) != FILE_TYPES[suffix]:
                raise ValueError("Định dạng tệp không khớp")
        sha = checksum.hexdigest()
        target = path / (sha + suffix)
        temporary.replace(target)
        return target.relative_to(DATA).as_posix(), sha


async def retry_files(codes=None, delay=4):
    """Fetch files that are still missing: all of them for the given codes, otherwise up to three per notice."""
    wanted = json.dumps(codes) if codes else None
    with catalog_db() as conn:
        pending = conn.execute(
            f"""SELECT m.source, m.code, m.version, m.item_key, m.label, m.source_url
               FROM procurement_notices n JOIN procurement_material m USING (source, code, version)
               WHERE {VISIBLE_NOTICE} AND (? IS NULL OR m.code IN (SELECT value FROM json_each(?)))
               AND m.file_path IS NULL AND m.source_url IS NOT NULL
               AND m.item_key LIKE 'attachment:%' ORDER BY n.published_on DESC, m.code, m.version, m.rowid""",
            (*VISIBLE_SOURCES, wanted, wanted),
        ).fetchall()
    by_notice = {}
    saved = failed = 0
    attempted = False
    limited = False
    async with file_client() as client:
        for item in pending:
            notice = item["code"], item["version"]
            suffix = Path(item["label"]).suffix.lower()
            if (suffix not in FILE_TYPES or (not codes and by_notice.get(notice, 0) >= 3)
                    or not valid_url(item["source_url"], OFFICIAL_HOSTS)):
                continue
            by_notice[notice] = by_notice.get(notice, 0) + 1
            if attempted:
                await asyncio.sleep(delay)
            attempted = True
            try:
                path, digest = await download(client, item["source_url"], suffix)
            except (httpx.HTTPError, ValueError) as error:
                failed += 1
                if isinstance(error, httpx.HTTPStatusError):
                    status = error.response.status_code
                    print(f"{notice[0]}/{notice[1]}: HTTP {status}.", flush=True)
                    if status in (401, 403, 429):
                        limited = True
                        break
                else:
                    print(f"{notice[0]}/{notice[1]}: {type(error).__name__}.", flush=True)
                continue
            with catalog_db() as conn:
                changed = conn.execute(
                    """UPDATE procurement_material SET file_path = ?, sha256 = ?
                       WHERE source = ? AND code = ? AND version = ? AND item_key = ?
                       AND source_url = ? AND file_path IS NULL""",
                    (path, digest, item["source"], *notice, item["item_key"], item["source_url"]),
                ).rowcount
            saved += changed
    print(f"Đã lưu thêm {saved} tệp từ URL gốc, còn {failed} tệp thử lại chưa tải được.", flush=True)
    if limited:
        raise ImportErrorFromSource("Cổng nguồn yêu cầu dừng. Các tệp còn lại được giữ để thử sau.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--until", type=date.fromisoformat, default=datetime.now(VIETNAM).date())
    cli.add_argument("--per-field", type=int, choices=range(1, 7), default=6)
    cli.add_argument("--limit", type=int, choices=range(1, 25), default=24)
    actions = cli.add_mutually_exclusive_group()
    actions.add_argument("--missing-documents", action="store_true", help="Bổ sung tài liệu cho các phiên bản chưa có bản lưu")
    actions.add_argument("--retry-files", action="store_true", help="Thử lại tệp e-GP đã có URL, không gọi MCP")
    actions.add_argument("--resume", action="store_true", help="Đọc các mã đã xếp hàng, không gọi tìm kiếm")
    cli.add_argument("--code", type=str.upper, nargs="+", help="Chỉ đọc hồ sơ của các mã này, theo thứ tự ghi, không gọi "
                     "tìm kiếm. Kèm --retry-files thì chỉ tải mọi tệp còn thiếu")
    cli.add_argument("--delay", type=int, default=4, help="Số giây nghỉ khi thử lại URL gốc, tối thiểu 4")
    args = cli.parse_args()
    if args.code and (args.resume or args.missing_documents or not all(map(CODE.fullmatch, args.code))):
        cli.error("--code cần mã TBMT hợp lệ, dùng riêng hoặc kèm --retry-files")
    if args.delay < 4:
        cli.error("--delay tối thiểu 4 giây")
    with catalog_db():
        pass
    try:
        asyncio.run(retry_files(args.code, args.delay) if args.retry_files else authorized_import(args))
    except BaseExceptionGroup as exc:
        while isinstance(exc, BaseExceptionGroup):
            exc = exc.exceptions[0]
        sys.exit(f"Chưa hoàn tất nhập hồ sơ ({type(exc).__name__}): "
                 + (str(exc) if isinstance(exc, ImportErrorFromSource) else "kiểm tra OAuth, kết nối và hạn mức."))
    except ImportErrorFromSource as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
