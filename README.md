# 全球贫困率数据分析 Demo

用公开国别面板数据回答一个问题：**过去三十年，全球每天生活费低于 3 美元的人口占比
下降了多少？谁降得最多？贫困又集中在哪里？**

项目从原始 CSV 出发，完成数据清洗、国家名对齐、人口加权、图表生成和单文件 HTML
报告输出，并附带单元测试。面向数据分析岗位作品集展示。

![报告预览](docs/report-preview.png)

📄 **在线报告**：<https://cvtsb452wn-sketch.github.io/global-poverty-analysis/> ·
[PDF 下载](docs/report.pdf)（4 页，含完整图表与表格）

## 关键发现

- **长期趋势**：1993–2021 年，人口加权贫困率从 **44.1% 降至 8.6%**，累计下降
  **35.5 个百分点**；各年覆盖相关国家人口的 85%–98%。
- **最新截面**：2021 年（80 国）中位数仅 **0.8%**，但国家间差异极大；中非共和国
  最高（**71.6%**），仍有 **13 个国家**高于 20%。
- **谁降得最多**：1990 → 2021 年，中国从 **83.1% 降至 0.0%**（−83.1 pp），
  印度尼西亚（−70.0 pp）、塞内加尔（−59.4 pp）、越南（−56.2 pp）、
  孟加拉国（−45.3 pp）紧随其后。

## 项目结构

```
data-analysis-demo/
├─ run.py                       # 一键运行：清洗 → 分析 → 图表 → 报告
├─ src/poverty/
│  ├─ config.py                 # 路径与分析口径参数
│  ├─ data.py                   # 读取与校验，剔除区域汇总/城乡拆分
│  ├─ population.py             # 人口数据加载与 OWID↔World Bank 国名别名
│  ├─ analysis.py               # 趋势、参考年、国家排名、长期变化
│  ├─ charts.py                 # matplotlib 图表（PNG）
│  └─ report.py                 # 单文件 HTML 报告（图表 base64 内嵌）
├─ scripts/fetch_population.py  # 重新拉取 World Bank 人口数据（可选）
├─ tests/test_pipeline.py       # 单元测试
├─ data/
│  ├─ share-of-population-...csv
│  ├─ population.csv            # 已缓存，运行 demo 无需联网
│  └─ README.md                 # 数据来源与字段说明
├─ docs/
│  ├─ index.html                # 在线报告（GitHub Pages）
│  ├─ report.pdf                # PDF 版报告
│  └─ report-preview.png
└─ output/                      # 运行后生成
   ├─ charts/                   # 3 张 PNG
   ├─ tables/                   # 3 份 CSV（utf-8-sig，Excel 可直接打开）
   └─ report.html               # 可独立分享的分析报告
```

## 快速开始

要求 Python 3.11+。

```bash
cd data-analysis-demo

# 1. 创建虚拟环境并安装依赖
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# 2. 一键运行
python run.py

# 3. 打开报告
start output\report.html        # macOS: open output/report.html
```

也可以指定自己的同结构 CSV：

```bash
python run.py --data path/to/your.csv
```

## 测试

```bash
python -m unittest discover -s tests -v
```

覆盖字段校验、区域汇总剔除、参考年选择、趋势覆盖率、人口匹配与变化计算。

## 方法说明（面试时重点讲这里）

1. **剔除不可比条目**：原始文件混有 World Bank 区域汇总（`Sub-Saharan Africa (WB)`）、
   世界口径（`World (excluding China)`）和城乡拆分（`China (rural)`）。直接排名会让
   汇总行挤进“国家”榜单，因此先过滤，保留 171 个国家层面序列。
2. **人口加权 + 国家内插值**：各国调查年份不连续，直接逐年求均值会因样本国家集合变化
   产生伪波动。做法是建立国家—年网格、在国家内对调查间隔做线性插值（不外推），
   再用 World Bank 人口数加权，得到“贫困人口占覆盖人口的比例”。
3. **覆盖率门槛**：只保留人口覆盖率 ≥80%、且每年至少 50 国的年份（1993–2021），
   避免早期或最新稀疏年份扭曲曲线。
4. **可比的时间窗口**：长期变化两端都取目标年 ±2 年内离目标年最近的**实测值**
   （约 1990 年与 2021 年），而不是各国不同的“最新值”；两端都有观测的 58 国参与排名。
5. **国名对齐**：维护显式别名表（如 `Russia → Russian Federation`），
   不用模糊匹配，避免静默错配；Taiwan、Palestine、Nauru 无可对齐人口数据，
   不进入趋势计算，但保留在截面排名中。

### 局限

- 曲线是插值后的估计值，不是逐年实测；插值假设贫困率在国家内线性变化。
- 人口数据来自 World Bank，未覆盖全部国家（约 98% 相关人口）。
- 描述性分析，不构成因果结论。

## 可继续扩展

- 按区域（撒哈拉以南非洲、南亚等）分组对比；
- 增加贫困线敏感性分析（$2.15 / $3 / $6.85）；
- 用 Plotly 或 ECharts 做交互式报告；
- 加入 bootstrap 置信区间或数据质量评分。

## 数据来源

- Our World in Data, *Share of population living in extreme poverty*（World Bank PIP 口径）：
  <https://ourworldindata.org/poverty>
- World Bank, *Population, total*（SP.POP.TOTL）：
  <https://data.worldbank.org/indicator/SP.POP.TOTL>

指标口径为每天生活费低于 3 美元（2017 年 PPP）的人口占比。原始文件名沿用
“extreme poverty” 叫法，但实际阈值是 $3/天，报告中统一使用准确表述。
