import os
import json
from datetime import datetime, timezone, timedelta
from scrapers.opentix import fetch_opentix_shows

def main():
    os.makedirs("docs", exist_ok=True)
    all_shows = []

    try:
        all_shows.extend(fetch_opentix_shows())
    except Exception as e:
        print(f"[OPENTIX 抓取失敗]: {e}")

    tz_tw = timezone(timedelta(hours=8))
    output = {
        "updated_at": datetime.now(tz_tw).strftime("%Y-%m-%d %H:%M:%S"),
        "shows": all_shows
    }

    with open("docs/shows_data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"成功寫入 {len(all_shows)} 筆節目資料至 docs/shows_data.json")

if __name__ == "__main__":
    main()
