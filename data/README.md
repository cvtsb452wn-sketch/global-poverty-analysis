# 数据说明

## 文件

- `share-of-population-living-in-extreme-poverty.csv`：主数据。原始文件 195 个国家 /
  地区、1963–2026 年、2,914 条观测；剔除 World Bank 区域汇总、世界口径与城乡拆分后，
  分析使用其中的 171 个国家、2,280 条观测。
- `population.csv`：World Bank 总人口（SP.POP.TOTL），217 个国家 / 1990–2024 年，
  其中 168 个可与 OWID 国家名对齐并用于人口加权。由
  `scripts/fetch_population.py` 生成并缓存，日常运行 demo 不需要联网。

## 字段

| 字段 | 含义 |
|---|---|
| `Country` | 国家或地区名称 |
| `Year` | 调查年份 |
| `Share below $3 a day` | 每天生活费低于 3 美元的人口占比（%），2017 年购买力平价 |

## 来源

Our World in Data — *Share of population living in extreme poverty*，原始数据来自
World Bank Poverty and Inequality Platform (PIP)。

- 数据集页面：<https://ourworldindata.org/poverty>
- 下载页：<https://ourworldindata.org/grapher/share-of-population-living-in-extreme-poverty>

注意：文件名沿用了 OWID 的 “extreme poverty” 叫法，但该列的口径是 **每天 3 美元**
（2017 PPP），不是 2.15 美元的国际贫困线。报告与代码中统一使用“每天生活费低于 3 美元”。

面板不平衡：各国调查年份不同，越新的年份覆盖国家越少（剔除汇总行后，2022 年 71 国，
2024 年 24 国）。本项目只使用覆盖度达标的年份，详见根目录 README 的“方法说明”。
