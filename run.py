"""一键运行：清洗数据 → 计算指标 → 生成图表 → 输出 HTML 报告。

用法:
    python run.py
    python run.py --data path/to/your.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.poverty import analysis, charts, config
from src.poverty.data import load_data
from src.poverty.population import load_population
from src.poverty.report import build_report

# Windows 控制台默认不是 UTF-8，避免中文输出乱码。
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="全球贫困率数据分析 demo")
    parser.add_argument(
        "--data", type=Path, default=config.RAW_CSV,
        help="原始 CSV 路径（默认使用 data/ 下的 OWID 数据）",
    )
    args = parser.parse_args()

    df = load_data(args.data)
    population = load_population(config.POPULATION_CSV)
    print("=" * 56)
    print("全球贫困率数据分析")
    print("=" * 56)
    print(f"数据: {df['country'].nunique()} 个国家 / {len(df)} 条记录 / "
          f"{df['year'].min()}–{df['year'].max()}")

    trend = analysis.global_trend(df, population)
    ref_year = analysis.reference_year(df)
    snapshot = analysis.country_snapshot(df, ref_year)
    change = analysis.long_term_change(df)
    stats = analysis.summary_stats(df, population)

    print(f"参考年: {ref_year}（{len(snapshot)} 国）"
          f"  平均 {stats['ref_mean']:.1f}%  中位数 {stats['ref_median']:.1f}%")
    print(f"趋势（人口加权）: {stats['trend_first_year']} 年 "
          f"{stats['trend_first_mean']:.1f}% → {stats['trend_last_year']} 年 "
          f"{stats['trend_last_mean']:.1f}%（-{stats['trend_drop_pp']:.1f} pp）")
    print(f"最高: {stats['top_country']} {stats['top_share']:.1f}%（{ref_year}）")
    print(f"降幅最大: {stats['biggest_drop_country']} "
          f"{stats['biggest_drop_from']:.1f}% → {stats['biggest_drop_to']:.1f}% "
          f"（-{stats['biggest_drop_pp']:.1f} pp）")

    chart_paths = {
        "trend": config.CHART_DIR / "01_global_trend.png",
        "top10": config.CHART_DIR / f"02_top10_{ref_year}.png",
        "dumbbell": config.CHART_DIR / "03_biggest_drops.png",
    }
    charts.chart_trend(trend, chart_paths["trend"])
    charts.chart_top10(snapshot, ref_year, chart_paths["top10"])
    charts.chart_dumbbell(change, chart_paths["dumbbell"])

    config.TABLE_DIR.mkdir(parents=True, exist_ok=True)
    trend.to_csv(config.TABLE_DIR / "global_trend.csv", index=False, encoding="utf-8-sig")
    snapshot.to_csv(config.TABLE_DIR / f"country_snapshot_{ref_year}.csv",
                    index=False, encoding="utf-8-sig")
    change.to_csv(config.TABLE_DIR / "long_term_change.csv",
                  index=False, encoding="utf-8-sig")

    report_path = build_report(stats, trend, snapshot, change, chart_paths,
                               config.REPORT_PATH)

    print("-" * 56)
    print(f"图表: {config.CHART_DIR}")
    print(f"表格: {config.TABLE_DIR}")
    print(f"报告: {report_path}")


if __name__ == "__main__":
    main()
