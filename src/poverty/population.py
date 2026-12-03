"""世界银行人口数据：加载与国名对齐。

OWID 与 World Bank 的国家命名有差异（如 Russia / Russian Federation），
这里维护一份显式别名表，避免模糊匹配带来的静默错误。
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

# OWID 名称 -> World Bank 名称。无法匹配的（Taiwan、Palestine、Nauru）
# 不在此表中，人口加权时会被自然排除。
COUNTRY_ALIASES = {
    "Cape Verde": "Cabo Verde",
    "Congo": "Congo, Rep.",
    "Democratic Republic of Congo": "Congo, Dem. Rep.",
    "East Timor": "Timor-Leste",
    "Egypt": "Egypt, Arab Rep.",
    "Gambia": "Gambia, The",
    "Iran": "Iran, Islamic Rep.",
    "Kyrgyzstan": "Kyrgyz Republic",
    "Laos": "Lao PDR",
    "Micronesia (country)": "Micronesia, Fed. Sts.",
    "Russia": "Russian Federation",
    "Saint Lucia": "St. Lucia",
    "Slovakia": "Slovak Republic",
    "South Korea": "Korea, Rep.",
    "Syria": "Syrian Arab Republic",
    "Turkey": "Turkiye",
    "Venezuela": "Venezuela, RB",
    "Vietnam": "Viet Nam",
    "Yemen": "Yemen, Rep.",
}


def load_population(path: str | Path) -> pd.DataFrame:
    """读取缓存的人口 CSV，返回 country / year / population。"""
    pop = pd.read_csv(path)
    missing = {"country", "year", "population"} - set(pop.columns)
    if missing:
        raise ValueError(f"人口数据缺少列: {sorted(missing)}")
    pop = pop[["country", "year", "population"]].copy()
    pop["year"] = pop["year"].astype(int)
    pop["population"] = pd.to_numeric(pop["population"], errors="coerce")
    pop = pop.dropna(subset=["population"])
    pop = pop[pop["population"] > 0]
    return pop.drop_duplicates(["country", "year"], keep="last").reset_index(drop=True)
