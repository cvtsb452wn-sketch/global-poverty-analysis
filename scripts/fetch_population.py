"""从 World Bank API 拉取人口数据，生成 data/population.csv。

只需在首次搭建或需要更新数据时运行：
    python scripts/fetch_population.py
之后数据分析完全离线，不需要联网。
"""
from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd

from src.poverty.population import COUNTRY_ALIASES

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8")

COUNTRIES_URL = "https://api.worldbank.org/v2/country?format=json&per_page=400"
POPULATION_URL = (
    "https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL"
    "?format=json&per_page=20000&date=1990:2024"
)
OUT_PATH = ROOT / "data" / "population.csv"
CACHE_DIR = ROOT / "data" / "wb-cache"


def _get_json(url: str, cache_name: str) -> list:
    """优先读本地缓存；没有缓存则联网下载，失败时重试 3 次。"""
    cache = CACHE_DIR / cache_name
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))

    req = urllib.request.Request(url, headers={"User-Agent": "poverty-demo/0.1"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(data), encoding="utf-8")
            return data
        except (TimeoutError, OSError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def main() -> None:
    countries = _get_json(COUNTRIES_URL, "countries.json")[1]
    country_rows = [c for c in countries if c["region"]["value"] != "Aggregates"]

    wb_names = {c["name"] for c in country_rows}

    # World Bank 名称 -> OWID 名称，用于把人口表对齐到贫困数据。
    wb_to_owid = {name: name for name in wb_names}
    for owid_name, wb_name in COUNTRY_ALIASES.items():
        if wb_name in wb_names:
            wb_to_owid[wb_name] = owid_name

    payload = _get_json(POPULATION_URL, "population.json")
    rows = []
    for item in payload[1]:
        if item["value"] is None:
            continue
        wb_name = item["country"]["value"]
        # 区域汇总不在国家名单里，会被这里一并过滤掉。
        owid_name = wb_to_owid.get(wb_name)
        if owid_name is None:
            continue
        rows.append({
            "country": owid_name,
            "year": int(item["date"]),
            "population": int(item["value"]),
        })

    pop = pd.DataFrame(rows).drop_duplicates(["country", "year"])
    pop = pop.sort_values(["country", "year"]).reset_index(drop=True)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    pop.to_csv(OUT_PATH, index=False, encoding="utf-8")
    print(f"已写入 {OUT_PATH}：{pop['country'].nunique()} 国 / {len(pop)} 条 / "
          f"{pop['year'].min()}–{pop['year'].max()}")


if __name__ == "__main__":
    main()
