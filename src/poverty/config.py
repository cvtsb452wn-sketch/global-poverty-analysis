"""项目路径与全局参数。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"
CHART_DIR = OUTPUT_DIR / "charts"
TABLE_DIR = OUTPUT_DIR / "tables"
REPORT_PATH = OUTPUT_DIR / "report.html"

RAW_CSV = DATA_DIR / "share-of-population-living-in-extreme-poverty.csv"
POPULATION_CSV = DATA_DIR / "population.csv"

# 分析口径：只使用覆盖度足够的年份，避免小样本均值误导。
MIN_COUNTRIES_TREND = 50       # 趋势线：每年至少 50 国
MIN_COVERAGE = 0.80            # 趋势线：参与国家的人口覆盖率至少 80%
MIN_COUNTRIES_REFERENCE = 80   # 参考年：最近一个至少 80 国有数据的年份

BASELINE_YEAR = 1990           # 长期变化基准年
BASELINE_TOLERANCE = 2         # 基准年前后允许的年份窗口
MIN_YEAR_SPAN = 20             # 基准年到最新观测至少相隔 20 年
