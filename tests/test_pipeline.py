"""pipeline 单元测试：python -m unittest discover -s tests -v"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.poverty import analysis, config
from src.poverty.data import load_data
from src.poverty.population import load_population


class PipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.df = load_data(config.RAW_CSV)
        cls.pop = load_population(config.POPULATION_CSV)

    def test_schema_and_bounds(self) -> None:
        self.assertEqual(list(self.df.columns), ["country", "year", "share"])
        self.assertTrue(self.df["share"].between(0, 100).all())
        self.assertEqual(len(self.df), len(self.df.drop_duplicates(["country", "year"])))

    def test_aggregates_removed(self) -> None:
        names = set(self.df["country"])
        self.assertNotIn("Sub-Saharan Africa (WB)", names)
        self.assertNotIn("China (rural)", names)
        self.assertNotIn("World (excluding China)", names)
        # 带括号但确实是国家的条目应保留。
        self.assertIn("Micronesia (country)", names)

    def test_reference_year(self) -> None:
        year = analysis.reference_year(self.df)
        counts = self.df.groupby("year").size()
        self.assertGreaterEqual(counts[year], config.MIN_COUNTRIES_REFERENCE)
        later = counts[counts.index > year]
        self.assertTrue((later < config.MIN_COUNTRIES_REFERENCE).all())

    def test_trend_coverage(self) -> None:
        trend = analysis.global_trend(self.df, self.pop)
        self.assertTrue((trend["n_countries"] >= config.MIN_COUNTRIES_TREND).all())
        self.assertTrue(trend["year"].is_monotonic_increasing)
        self.assertTrue(trend["mean_share"].between(0, 100).all())

    def test_population_join(self) -> None:
        merged = self.df.merge(self.pop, on=["country", "year"], how="inner")
        # 绝大多数国家应能匹配到人口数据。
        matched = merged["country"].nunique() / self.df["country"].nunique()
        self.assertGreater(matched, 0.95)

    def test_snapshot_sorted(self) -> None:
        year = analysis.reference_year(self.df)
        snap = analysis.country_snapshot(self.df, year)
        self.assertTrue(snap["share"].is_monotonic_decreasing)

    def test_long_term_change_math(self) -> None:
        change = analysis.long_term_change(self.df)
        self.assertFalse(change.empty)
        expected = change["share_end"] - change["share_base"]
        self.assertTrue((change["change_pp"] - expected).abs().max() < 1e-9)
        self.assertTrue(
            ((change["year_end"] - change["year_base"]) >= config.MIN_YEAR_SPAN).all()
        )
        # 结束年应落在参考年 ±tolerance 窗口内。
        ref = analysis.reference_year(self.df)
        self.assertTrue(
            change["year_end"].between(
                ref - config.BASELINE_TOLERANCE, ref + config.BASELINE_TOLERANCE
            ).all()
        )


if __name__ == "__main__":
    unittest.main()
