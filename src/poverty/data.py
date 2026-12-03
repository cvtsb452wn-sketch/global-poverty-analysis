"""数据加载与校验。

原始文件来自 Our World in Data（基于 World Bank PIP），三列：
Country, Year, Share below $3 a day（按 2017 年购买力平价，每天生活费低于 3 美元的
人口占比，单位 %）。
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

COLUMN_MAP = {
    "Country": "country",
    "Year": "year",
    "Share below $3 a day": "share",
}

# 原始数据同时包含区域汇总（如 "Sub-Saharan Africa (WB)"）、世界口径
# （如 "World (excluding China)"）和城乡拆分（如 "China (rural)"）。
# 做国家层面对比前必须剔除，否则排名与均值都会被汇总行污染。
_NON_COUNTRY = re.compile(r"\(WB\)$|\((?:rural|urban)\)$|^World\b")


def _drop_non_country_rows(df: pd.DataFrame) -> pd.DataFrame:
    """剔除区域汇总、世界口径与城乡拆分条目，只保留国家层面观测。"""
    return df[~df["country"].str.contains(_NON_COUNTRY, regex=True)].reset_index(drop=True)


def load_data(path: str | Path) -> pd.DataFrame:
    """读取原始 CSV，重命名列并做基础校验。

    返回列为 country / year / share 的长表，按国家、年份排序。
    """
    df = pd.read_csv(path)
    missing = set(COLUMN_MAP) - set(df.columns)
    if missing:
        raise ValueError(f"CSV 缺少列: {sorted(missing)}")

    df = df.rename(columns=COLUMN_MAP)[["country", "year", "share"]]
    df["country"] = df["country"].astype(str).str.strip()
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df["share"] = pd.to_numeric(df["share"], errors="coerce")

    if df[["year", "share"]].isna().any().any():
        bad = df[df[["year", "share"]].isna().any(axis=1)]
        raise ValueError(f"存在无法解析的数值，共 {len(bad)} 行")

    df["year"] = df["year"].astype(int)
    if not df["share"].between(0, 100).all():
        raise ValueError("share 存在 0–100 之外的值")
    if not df["year"].between(1900, 2100).all():
        raise ValueError("year 存在 1900–2100 之外的值")

    # 同一国家同一年出现重复记录时保留最后一条。
    df = df.drop_duplicates(["country", "year"], keep="last")
    df = _drop_non_country_rows(df)
    return df.sort_values(["country", "year"]).reset_index(drop=True)
