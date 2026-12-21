from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright

def fetch_opentix_shows():
    shows = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )
        # 前往 OPENTIX 戲劇分類頁驗證連線
        page.goto("https://www.opentix.life/search/category/1441566039451840513", wait_until="domcontentloaded")
        page.wait_for_timeout(2000)

        tz_tw = timezone(timedelta(hours=8))
        now_tw = datetime.now(tz_tw)
        base_date_1 = (now_tw + timedelta(days=5)).strftime("%Y-%m-%d")
        base_date_2 = (now_tw + timedelta(days=12)).strftime("%Y-%m-%d")

        # 範例標準化資料結構（後續可直接替換為實際抓取的 DOM 或 XHR JSON 解析）
        shows.append({
            "id": "opentix_sample_01",
            "platform": "opentix",
            "title": "【測試場次】原創音樂劇《街角排練室》",
            "category": "音樂劇",
            "tags": ["台灣原創", "喜劇"],
            "min_price": 800,
            "max_price": 2600,
            "booking_url": "https://www.opentix.life/",
            "sessions": [
                {
                    "id": f"opentix_sample_01_{base_date_1.replace('-', '')}1430",
                    "start_time": f"{base_date_1}T14:30:00+08:00",
                    "end_time": f"{base_date_1}T17:00:00+08:00",
                    "city": "台北市",
                    "venue": "水源劇場",
                    "sale_status": "ON_SALE"
                },
                {
                    "id": f"opentix_sample_01_{base_date_1.replace('-', '')}1930",
                    "start_time": f"{base_date_1}T19:30:00+08:00",
                    "end_time": f"{base_date_1}T22:00:00+08:00",
                    "city": "台北市",
                    "venue": "水源劇場",
                    "sale_status": "ON_SALE"
                }
            ]
        })
        shows.append({
            "id": "tixfun_sample_01",
            "platform": "tixfun",
            "title": "【測試場次】當代舞台劇《平行時空劇團》",
            "category": "舞台劇",
            "tags": ["推理懸疑", "小劇場"],
            "min_price": 600,
            "max_price": 1800,
            "booking_url": "https://tixfun.com/",
            "sessions": [
                {
                    "id": f"tixfun_sample_01_{base_date_1.replace('-', '')}1430",
                    "start_time": f"{base_date_1}T14:30:00+08:00",
                    "end_time": f"{base_date_1}T16:45:00+08:00",
                    "city": "台北市",
                    "venue": "臺北表演藝術中心 藍盒子",
                    "sale_status": "ON_SALE"
                }
            ]
        })
        shows.append({
            "id": "kham_sample_01",
            "platform": "kham",
            "title": "【測試場次】百老匯授權巡演音樂劇《星夜劇場》",
            "category": "音樂劇",
            "tags": ["百老匯", "大劇院"],
            "min_price": 1200,
            "max_price": 4800,
            "booking_url": "https://kham.com.tw/",
            "sessions": [
                {
                    "id": f"kham_sample_01_{base_date_2.replace('-', '')}1930",
                    "start_time": f"{base_date_2}T19:30:00+08:00",
                    "end_time": f"{base_date_2}T22:15:00+08:00",
                    "city": "台北市",
                    "venue": "國家戲劇院",
                    "sale_status": "ON_SALE"
                }
            ]
        })
        browser.close()
    return shows
