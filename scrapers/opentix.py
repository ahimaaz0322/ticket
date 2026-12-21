from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright

def fetch_opentix_shows():
    shows = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        # 前往 OPENTIX 戲劇分類頁驗證連線
        page.goto("https://www.opentix.life/search/category/1441566039451840513", wait_until="domcontentloaded")
        page.wait_for_timeout(2000)

        # 範例資料結構（後續可替換為實際抓取的 DOM 或 XHR JSON 解析）
        base_date = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d")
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
                    "id": f"opentix_sample_01_{base_date.replace('-', '')}1430",
                    "start_time": f"{base_date}T14:30:00+08:00",
                    "end_time": f"{base_date}T17:00:00+08:00",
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
                    "id": f"tixfun_sample_01_{base_date.replace('-', '')}1430",
                    "start_time": f"{base_date}T14:30:00+08:00",
                    "end_time": f"{base_date}T16:45:00+08:00",
                    "city": "台北市",
                    "venue": "臺北表演藝術中心 藍盒子",
                    "sale_status": "ON_SALE"
                }
            ]
        })
        browser.close()
    return shows
