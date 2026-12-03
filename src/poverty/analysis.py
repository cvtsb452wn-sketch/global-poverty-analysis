"""分析指标计算。"""
from __future__ import annotations

import pandas as pd

from . import config


def global_trend(
    df: pd.DataFrame,
    population: pd.DataFrame,
    min_countries: int = config.MIN_COUNTRIES_TREND,
    min_coverage: float = config.MIN_COVERAGE,
) -> pd.DataFrame:
    """构建人口加权的全球贫困率时间序列。

    各国调查年份不连续，直接逐年平均会因“样本国家集合变化”产生伪波动。
    这里分三步：
    1. 建立国家—年网格，在国家内部对调查间隔做线性插值（不外推）；
    2. 用 World Bank 人口数加权，得到“贫困人口占覆盖人口的比例”；
    3. 只保留当年至少 min_countries 个国家、且人口覆盖率达到 min_coverage 的年份。

    返回列：year / mean_share（人口加权）/ unweighted_mean / median_share /
    n_countries / population / coverage。
    """
    countries = sorted(df["country"].unique())
    years = range(int(population["year"].min()), int(population["year"].max()) + 1)

    grid = pd.MultiIndex.from_product(
        [countries, years], names=["country", "year"]
    ).to_frame(index=False)
    panel = grid.merge(df, on=["country", "year"], how="left")
    panel = panel.sort_values(["country", "year"])
    panel["share"] = panel.groupby("country")["share"].transform(
        lambda s: s.interpolate(method="linear", limit_area="inside")
    )
    panel = panel.merge(population, on=["country", "year"], how="left")

    total_pop = panel.groupby("year")["population"].sum()
    valid = panel[panel["share"].notna() & panel["population"].notna()].copy()
    valid["weighted_share"] = valid["share"] * valid["population"]

    g = (
        valid.groupby("year")
        .agg(
            n_countries=("country", "size"),
            population=("population", "sum"),
            unweighted_mean=("share", "mean"),
            median_share=("share", "median"),
            weighted_share_sum=("weighted_share", "sum"),
        )
        .reset_index()
    )
    g["mean_share"] = g["weighted_share_sum"] / g["population"]
    g["coverage"] = g["population"] / g["year"].map(total_pop)

    keep = (g["n_countries"] >= min_countries) & (g["coverage"] >= min_coverage)
    return (
        g[keep][["year", "mean_share", "unweighted_mean", "median_share",
                 "n_countries", "population", "coverage"]]
        .reset_index(drop=True)
    )


def reference_year(df: pd.DataFrame, min_countries: int = config.MIN_COUNTRIES_REFERENCE) -> int:
    """返回最近一个至少 min_countries 国有数据的年份。"""
    counts = df.groupby("year").size()
    eligible = counts[counts >= min_countries]
    if eligible.empty:
        raise ValueError(f"没有年份覆盖 {min_countries} 个以上国家")
    return int(eligible.index.max())


def country_snapshot(df: pd.DataFrame, year: int) -> pd.DataFrame:
    """取指定年份各国贫困率，返回 country / share，按 share 降序。"""
    snap = df[df["year"] == year][["country", "share"]].copy()
    if snap.empty:
        raise ValueError(f"{year} 年没有数据")
    return snap.sort_values("share", ascending=False).reset_index(drop=True)


def _closest_year(df: pd.DataFrame, target: int, tolerance: int,
                  prefix: str) -> pd.DataFrame:
    """取每国在 target ± tolerance 内离 target 最近的一条观测。"""
    window = df[df["year"].between(target - tolerance, target + tolerance)].copy()
    if window.empty:
        raise ValueError(f"{target} ±{tolerance} 年没有数据")
    window["distance"] = (window["year"] - target).abs()
    window = (
        window.sort_values(["country", "distance", "year"])
        .drop_duplicates("country", keep="first")
        .rename(columns={"year": f"year_{prefix}", "share": f"share_{prefix}"})
    )
    return window[["country", f"year_{prefix}", f"share_{prefix}"]]


def long_term_change(
    df: pd.DataFrame,
    baseline_year: int = config.BASELINE_YEAR,
    end_year: int | None = None,
    tolerance: int = config.BASELINE_TOLERANCE,
    min_span: int = config.MIN_YEAR_SPAN,
) -> pd.DataFrame:
    """计算每国从基准年前后到结束年前后的变化（百分点）。

    两端都取 ±tolerance 年内离目标年最近的观测，要求至少相隔 min_span 年，
    这样所有国家比较的是同一时间窗口，而不是各自不同的“最新值”。
    end_year 默认为数据中最近一个覆盖足够的年份（参考年）。

    返回列：country / year_base / share_base / year_end / share_end / change_pp，
    按变化幅度升序（降幅最大在前）。
    """
    if end_year is None:
        end_year = reference_year(df)

    base = _closest_year(df, baseline_year, tolerance, "base")
    end = _closest_year(df, end_year, tolerance, "end")

    merged = base.merge(end, on="country", how="inner")
    merged = merged[(merged["year_end"] - merged["year_base"]) >= min_span].copy()
    merged["change_pp"] = merged["share_end"] - merged["share_base"]
    return merged.sort_values("change_pp").reset_index(drop=True)


def summary_stats(df: pd.DataFrame, population: pd.DataFrame) -> dict:
    """生成报告页眉用的关键指标。"""
    ref_year = reference_year(df)
    snap = country_snapshot(df, ref_year)
    trend = global_trend(df, population)
    change = long_term_change(df)

    first, last = trend.iloc[0], trend.iloc[-1]
    top = snap.iloc[0]
    biggest_drop = change.iloc[0]

    return {
        "ref_year": ref_year,
        "ref_n": len(snap),
        "ref_mean": float(snap["share"].mean()),
        "ref_median": float(snap["share"].median()),
        "ref_high_count": int((snap["share"] >= 20).sum()),
        "trend_first_year": int(first["year"]),
        "trend_first_mean": float(first["mean_share"]),
        "trend_last_year": int(last["year"]),
        "trend_last_mean": float(last["mean_share"]),
        "trend_drop_pp": float(first["mean_share"] - last["mean_share"]),
        "top_country": str(top["country"]),
        "top_share": float(top["share"]),
        "biggest_drop_country": str(biggest_drop["country"]),
        "biggest_drop_pp": float(-biggest_drop["change_pp"]),
        "biggest_drop_from": float(biggest_drop["share_base"]),
        "biggest_drop_to": float(biggest_drop["share_end"]),
        "change_n": len(change),
        "change_end_year": int(change["year_end"].median()),
    }
