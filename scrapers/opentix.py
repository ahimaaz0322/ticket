import re
import json
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright

TZ_TW = timezone(timedelta(hours=8))

# 主題標籤關鍵字對照表（可依個人喜好自由增減）
TAG_KEYWORDS = {
    "音樂劇": ["音樂劇", "musical", "歌舞"],
    "喜劇": ["喜劇", "搞笑", "荒謬", "脫口秀", "漫才"],
    "推理懸疑": ["推理", "懸疑", "偵探", "謀殺", "驚悚"],
    "台灣原創": ["原創", "台語", "本土", "台灣故事"],
    "文學改編": ["改編", "小說", "原著", "經典"],
    "百老匯/國際": ["百老匯", "倫敦西區", "外百老匯", "國際巡演", "授權"],
    "親子家庭": ["親子", "兒童", "全家", "繪本"],
    "沉浸式": ["沉浸式", "環境劇場", "互動"],
}


def classify_category(title: str, raw_text: str) -> str:
    combined = f"{title} {raw_text}".lower()
    if any(k in combined for k in ["音樂劇", "musical"]):
        return "音樂劇"
    if any(k in combined for k in ["歌仔戲", "京劇", "布袋戲", "豫劇", "崑曲", "傳統戲曲", "相聲"]):
        return "傳統戲曲"
    if any(k in combined for k in ["沉浸式", "環境劇場"]):
        return "沉浸式/其他"
    return "舞台劇"


def extract_tags(title: str, raw_text: str) -> list[str]:
    combined = f"{title} {raw_text}".lower()
    tags = []
    for tag, keywords in TAG_KEYWORDS.items():
        if any(kw.lower() in combined for kw in keywords):
            tags.append(tag)
    return tags[:5]


def extract_city(venue: str) -> str:
    if not venue:
        return "其他"
    city_map = [
        ("台北市", ["臺北", "台北", "國家戲劇院", "國家音樂廳", "水源劇場", "城市舞台", "北藝", "親子劇場", "華山", "松菸", "兩廳院"]),
        ("新北市", ["新北", "板橋", "淡水", "新莊", "藝文中心"]),
        ("桃園市", ["桃園", "中壢", "展演中心"]),
        ("台中市", ["臺中", "台中", "歌劇院", "中山堂", "屯區"]),
        ("台南市", ["臺南", "台南", "文化中心"]),
        ("高雄市", ["高雄", "衛武營", "駁二", "大東", "至德堂"]),
    ]
    for city, keys in city_map:
        if any(k in venue for k in keys):
            return city
    return "其他"


def parse_prices(price_candidates: list) -> tuple[int, int]:
    nums = []
    for item in price_candidates:
        if isinstance(item, (int, float)) and item >= 100:
            nums.append(int(item))
        elif isinstance(item, str):
            for match in re.findall(r"\b\d{3,5}\b", item.replace(",", "")):
                val = int(match)
                if 100 <= val <= 30000:
                    nums.append(val)
    if not nums:
        return 0, 0
    return min(nums), max(nums)


def ms_to_iso_tw(ms_val) -> str:
    try:
        ts = float(ms_val)
        if ts > 1e11:  # 毫秒轉秒
            ts /= 1000.0
        dt = datetime.fromtimestamp(ts, tz=TZ_TW)
        return dt.strftime("%Y-%m-%dT%H:%M:%S+08:00")
    except Exception:
        return ""


def add_default_duration(start_iso: str, minutes: int = 150) -> str:
    try:
        dt = datetime.fromisoformat(start_iso)
        return (dt + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%S+08:00")
    except Exception:
        return start_iso


def parse_event_from_api_payload(event_id: str, payload: dict, booking_url: str) -> dict | None:
    """從 OPENTIX 後端回傳的節目 JSON 結構中提取標準欄位"""
    data = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    title = data.get("title") or data.get("name") or data.get("programName")
    if not title:
        return None

    desc = str(data.get("description") or data.get("introduce") or data.get("subTitle") or "")
    category = classify_category(title, desc)
    tags = extract_tags(title, desc)

    # 萃取票價
    raw_prices = []
    for key in ["prices", "priceList", "ticketPrices", "minPrice", "maxPrice", "priceRange"]:
        val = data.get(key)
        if isinstance(val, list):
            raw_prices.extend(val)
        elif val is not None:
            raw_prices.append(val)
    min_price, max_price = parse_prices(raw_prices)

    # 萃取場次
    sessions = []
    raw_sessions = (
        data.get("sessions")
        or data.get("performances")
        or data.get("events")
        or data.get("showTimes")
        or []
    )
    if isinstance(raw_sessions, list):
        for idx, s in enumerate(raw_sessions):
            if not isinstance(s, dict):
                continue
            start_raw = s.get("startTime") or s.get("beginTime") or s.get("playTime") or s.get("date")
            start_iso = ""
            if isinstance(start_raw, (int, float)):
                start_iso = ms_to_iso_tw(start_raw)
            elif isinstance(start_raw, str):
                # 嘗試解析字串格式時間
                cleaned = start_raw.replace("/", "-").strip()
                m = re.search(r"(\d{4}-\d{2}-\d{2})[T\s](\d{2}:\d{2})", cleaned)
                if m:
                    start_iso = f"{m.group(1)}T{m.group(2)}:00+08:00"

            if not start_iso:
                continue

            # 過濾掉已經結束的過去場次
            if datetime.fromisoformat(start_iso) < datetime.now(TZ_TW) - timedelta(hours=6):
                continue

            end_raw = s.get("endTime")
            end_iso = ms_to_iso_tw(end_raw) if isinstance(end_raw, (int, float)) else add_default_duration(start_iso)

            venue = (
                s.get("placeName")
                or s.get("venueName")
                or (s.get("place", {}).get("name") if isinstance(s.get("place"), dict) else "")
                or "場館詳見官網"
            )
            sold_out = bool(s.get("isSoldOut") or s.get("soldOut"))
            sessions.append({
                "id": f"opentix_{event_id}_{idx}_{start_iso[:16].replace('-', '').replace(':', '').replace('T', '')}",
                "start_time": start_iso,
                "end_time": end_iso,
                "city": extract_city(venue),
                "venue": venue,
                "sale_status": "SOLD_OUT" if sold_out else "ON_SALE",
            })

            # 若單一場次內含票價陣列也一併納入計算
            if min_price == 0 and isinstance(s.get("prices"), list):
                min_price, max_price = parse_prices(s["prices"])

    if not sessions:
        return None

    return {
        "id": f"opentix_{event_id}",
        "platform": "opentix",
        "title": title.strip(),
        "category": category,
        "tags": tags,
        "min_price": min_price,
        "max_price": max_price,
        "booking_url": booking_url,
        "sessions": sessions,
    }


def parse_event_from_dom(page, event_id: str, booking_url: str) -> dict | None:
    """備援方案：若 API 攔截未命中，直接從渲染後的網頁 DOM 與 JSON-LD 萃取"""
    title = ""
    h1 = page.locator("h1").first
    if h1.count() > 0:
        title = h1.inner_text().strip()
    if not title:
        title = page.title().split("|")[0].strip()
    if not title or "OPENTIX" in title:
        return None

    body_text = page.locator("body").inner_text()
    category = classify_category(title, body_text[:1500])
    tags = extract_tags(title, body_text[:1500])

    # 從內文抓取票價數字（尋找「票價」附近或 NT$ 金額）
    price_matches = re.findall(r"(?:NT\$|票價[^\d]{0,10})([\d,、/\s]+)", body_text)
    min_price, max_price = parse_prices(price_matches)

    # 從頁面文字抽取所有場次日期時間，例如 2026/12/26 (六) 14:30 或 2026-12-26 19:30
    sessions = []
    seen_times = set()
    time_pattern = re.finditer(
        r"(202\d)[/-](\d{1,2})[/-](\d{1,2})\s*(?:\([一二三四五六日]\))?\s*(\d{1,2}):(\d{2})",
        body_text,
    )
    for idx, m in enumerate(time_pattern):
        y, mo, d, hh, mm = m.groups()
        start_iso = f"{y}-{int(mo):02d}-{int(d):02d}T{int(hh):02d}:{mm}:00+08:00"
        if start_iso in seen_times:
            continue
        seen_times.add(start_iso)

        try:
            if datetime.fromisoformat(start_iso) < datetime.now(TZ_TW) - timedelta(hours=6):
                continue
        except ValueError:
            continue

        # 嘗試抓取該時間點後方同一行或下一行的場館名稱
        after_snippet = body_text[m.end() : m.end() + 80]
        venue_match = re.search(r"([^\n\r]{2,25}(?:劇場|劇院|演藝廳|音樂廳|中心|空間|廳|館|基地|盒子))", after_snippet)
        venue = venue_match.group(1).strip() if venue_match else "場館詳見官網"

        sessions.append({
            "id": f"opentix_{event_id}_dom_{idx}",
            "start_time": start_iso,
            "end_time": add_default_duration(start_iso),
            "city": extract_city(venue),
            "venue": venue,
            "sale_status": "ON_SALE",
        })

    if not sessions:
        return None

    return {
        "id": f"opentix_{event_id}",
        "platform": "opentix",
        "title": title,
        "category": category,
        "tags": tags,
        "min_price": min_price,
        "max_price": max_price,
        "booking_url": booking_url,
        "sessions": sessions,
    }


def fetch_opentix_shows(max_events: int = 35) -> list[dict]:
    """
    抓取 OPENTIX 戲劇／音樂劇分類下正在售票的真實節目與場次
    max_events: 每次排程最多深入解析的節目數量（35 筆約需 45~60 秒，適合 GitHub Actions 每日執行）
    """
    shows = []
    # OPENTIX 戲劇分類頁（涵蓋舞台劇、音樂劇、傳統戲曲）
    category_urls = [
        "https://www.opentix.life/search/category/1441566039451840513",
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 900},
            locale="zh-TW",
        )
        page = context.new_page()

        event_links = {}
        for url in category_urls:
            try:
                page.goto(url, wait_until="networkidle", timeout=30000)
                page.wait_for_timeout(2500)

                # 向下捲動 3 次觸發懶載入更多節目卡片
                for _ in range(3):
                    page.mouse.wheel(0, 2500)
                    page.wait_for_timeout(1200)

                anchors = page.locator("a[href*='/event/']").all()
                for a in anchors:
                    href = a.get_attribute("href") or ""
                    m = re.search(r"/event/(\d+)", href)
                    if m:
                        eid = m.group(1)
                        event_links[eid] = f"https://www.opentix.life/event/{eid}"
            except Exception as e:
                print(f"[OPENTIX 列表頁載入警告] {url}: {e}")

        print(f"OPENTIX 共偵測到 {len(event_links)} 個不重複節目連結，準備抓取前 {max_events} 筆詳情...")

        for eid, event_url in list(event_links.items())[:max_events]:
            captured_payloads = []

            def handle_response(response):
                try:
                    if eid in response.url and "application/json" in (response.headers.get("content-type") or ""):
                        captured_payloads.append(response.json())
                except Exception:
                    pass

            page.on("response", handle_response)
            try:
                page.goto(event_url, wait_until="domcontentloaded", timeout=25000)
                page.wait_for_timeout(2200)

                parsed_show = None
                # 1. 優先嘗試從攔截到的 API JSON 解析
                for payload in captured_payloads:
                    if isinstance(payload, dict):
                        parsed_show = parse_event_from_api_payload(eid, payload, event_url)
                        if parsed_show:
                            break

                # 2. 若未攔截到符合格式的 JSON，改用 DOM 頁面解析
                if not parsed_show:
                    parsed_show = parse_event_from_dom(page, eid, event_url)

                if parsed_show:
                    shows.append(parsed_show)
                    print(f"  ✓ 已抓取：{parsed_show['title']}（{len(parsed_show['sessions'])} 場）")
            except Exception as e:
                print(f"  ✗ 節目 {eid} 解析略過: {e}")
            finally:
                page.remove_listener("response", handle_response)

        browser.close()

    return shows


if __name__ == "__main__":
    result = fetch_opentix_shows(max_events=5)
    print(json.dumps(result, ensure_ascii=False, indent=2))
