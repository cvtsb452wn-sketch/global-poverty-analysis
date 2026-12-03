"""生成单文件 HTML 报告（图表以 base64 内嵌，方便直接分享）。"""
from __future__ import annotations

import base64
import datetime as dt
import html
from pathlib import Path

import pandas as pd

CSS = """
:root {
  color-scheme: light;
  --page: #f9f9f9;
  --surface: #ffffff;
  --ink: #191919;
  --ink-2: #666666;
  --line: #e7e7e7;
  --accent: #257de0;
  --accent-soft: #eaf3fd;
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--page); color: var(--ink);
  font-family: system-ui, -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
  line-height: 1.65;
}
main { max-width: 980px; margin: 0 auto; padding: 40px 20px 64px; }
.eyebrow {
  display: inline-block; font-size: 12px; letter-spacing: .12em;
  text-transform: uppercase; color: var(--accent); font-weight: 600;
  background: var(--accent-soft); padding: 4px 10px; border-radius: 999px;
}
h1 { font-size: clamp(24px, 3.4vw, 32px); line-height: 1.25; margin: 14px 0 8px; }
.lede { color: var(--ink-2); font-size: 15px; max-width: 760px; margin: 0; }
.meta { color: var(--ink-2); font-size: 13px; margin-top: 10px; }
.kpis {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px; margin: 28px 0 8px;
}
.kpi {
  background: var(--surface); border: 1px solid var(--line);
  border-radius: 12px; padding: 16px 18px;
}
.kpi .label { font-size: 12.5px; color: var(--ink-2); }
.kpi .value { font-size: 28px; font-weight: 650; margin: 2px 0 0; letter-spacing: -.01em; }
.kpi .note { font-size: 12px; color: var(--ink-2); }
section {
  background: var(--surface); border: 1px solid var(--line);
  border-radius: 14px; padding: 24px 24px 20px; margin-top: 20px;
}
section h2 { font-size: 19px; margin: 0 0 4px; }
section p.caption { color: var(--ink-2); font-size: 14px; margin: 0 0 16px; }
section img { width: 100%; height: auto; display: block; border-radius: 6px; }
table { width: 100%; border-collapse: collapse; font-size: 13.5px; margin-top: 18px; }
caption { text-align: left; color: var(--ink-2); font-size: 12.5px; padding-bottom: 8px; }
th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--line); }
th { color: var(--ink-2); font-weight: 600; font-size: 12.5px; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
tbody tr:last-child td { border-bottom: none; }
.notes { font-size: 13.5px; color: var(--ink-2); }
.notes ul { padding-left: 20px; margin: 8px 0 0; }
footer { color: var(--ink-2); font-size: 12.5px; margin-top: 24px; }
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
@media (max-width: 560px) { section { padding: 18px 16px; } }

@page { size: A4; margin: 12mm; }
@media print {
  body {
    background: #fff;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }
  main { max-width: none; padding: 0; }
  .kpis, section img, table { break-inside: avoid; }
  section h2, section p.caption { break-after: avoid; }
  a { color: var(--ink); }
}
"""


def _img_data_uri(path: Path) -> str:
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{data}"


def _table(headers: list[str], rows: list[list[str]], numeric_cols: set[int],
           caption: str) -> str:
    head = "".join(
        f'<th class="{"num" if i in numeric_cols else ""}">{html.escape(h)}</th>'
        for i, h in enumerate(headers)
    )
    body = []
    for row in rows:
        cells = "".join(
            f'<td class="{"num" if i in numeric_cols else ""}">{html.escape(str(c))}</td>'
            for i, c in enumerate(row)
        )
        body.append(f"<tr>{cells}</tr>")
    return (
        f"<table><caption>{html.escape(caption)}</caption>"
        f"<thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"
    )


def build_report(
    stats: dict,
    trend: pd.DataFrame,
    snapshot: pd.DataFrame,
    change: pd.DataFrame,
    chart_paths: dict[str, Path],
    out_path: Path,
) -> Path:
    generated = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    ref_year = stats["ref_year"]

    top_rows = [
        [str(i), row["country"], f"{row['share']:.1f}"]
        for i, (_, row) in enumerate(snapshot.head(10).iterrows(), start=1)
    ]
    change_rows = [
        [row["country"], f"{int(row['year_base'])}", f"{row['share_base']:.1f}",
         f"{int(row['year_end'])}", f"{row['share_end']:.1f}",
         f"{row['change_pp']:+.1f}"]
        for _, row in change.head(10).iterrows()
    ]

    html_doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>全球贫困率数据分析 | Demo</title>
<style>{CSS}</style>
</head>
<body>
<main>
  <span class="eyebrow">Data Analysis Demo</span>
  <h1>全球每天生活费低于 3 美元的人口占比，过去三十年发生了什么？</h1>
  <p class="lede">
    基于 Our World in Data（World Bank PIP）的国别面板数据，观察 {stats['trend_first_year']}–
    {stats['trend_last_year']} 年的变化，并找出降幅最大与贫困率仍最高的国家。
  </p>
  <p class="meta">数据口径：每天生活费低于 3 美元（2017 年购买力平价）· 报告生成于 {generated}</p>

  <div class="kpis">
    <div class="kpi">
      <div class="label">{ref_year} 年平均贫困率</div>
      <div class="value">{stats['ref_mean']:.1f}%</div>
      <div class="note">{stats['ref_n']} 个国家未加权平均</div>
    </div>
    <div class="kpi">
      <div class="label">人口加权贫困率变化</div>
      <div class="value">−{stats['trend_drop_pp']:.1f} pp</div>
      <div class="note">{stats['trend_first_year']} → {stats['trend_last_year']}</div>
    </div>
    <div class="kpi">
      <div class="label">降幅最大的国家</div>
      <div class="value">{html.escape(stats['biggest_drop_country'])}</div>
      <div class="note">−{stats['biggest_drop_pp']:.1f} 个百分点</div>
    </div>
    <div class="kpi">
      <div class="label">{ref_year} 年贫困率 ≥ 20%</div>
      <div class="value">{stats['ref_high_count']}</div>
      <div class="note">个国家（共 {stats['ref_n']} 个）</div>
    </div>
  </div>

  <section>
    <h2>1. 长期趋势：缓慢但持续的下降</h2>
    <p class="caption">
      从 {stats['trend_first_year']} 年的 {stats['trend_first_mean']:.1f}% 降至
      {stats['trend_last_year']} 年的 {stats['trend_last_mean']:.1f}%，
      累计下降 {stats['trend_drop_pp']:.1f} 个百分点。各国调查年份不连续，
      曲线在国家内对调查间隔做线性插值后按人口加权，只保留人口覆盖率 80% 以上、
      且至少 50 国有数据的年份。
    </p>
    <img src="{_img_data_uri(chart_paths['trend'])}" alt="全球贫困率长期趋势折线图">
  </section>

  <section>
    <h2>2. 最新截面：贫困集中在哪里</h2>
    <p class="caption">
      {ref_year} 年是最近一个覆盖至少 80 个国家的年份（{stats['ref_n']} 国）。
      贫困率最高的是 {html.escape(stats['top_country'])}（{stats['top_share']:.1f}%），
      有 {stats['ref_high_count']} 个国家仍高于 20%。
    </p>
    <img src="{_img_data_uri(chart_paths['top10'])}" alt="{ref_year} 年贫困率最高的十个国家条形图">
    {_table(["排名", "国家", f"{ref_year} 年贫困率（%）"], top_rows, {0, 2},
            f"表 1：{ref_year} 年贫困率最高的 10 个国家（按 share 排序）")}
  </section>

  <section>
    <h2>3. 谁降得最多：1990 → {stats['change_end_year']}</h2>
    <p class="caption">
      两端各取约 1990 年与 {stats['change_end_year']} 年前后离目标年最近的观测，
      共 {stats['change_n']} 个国家可比较。降幅最大的是
      {html.escape(stats['biggest_drop_country'])}：从 {stats['biggest_drop_from']:.1f}% 降至
      {stats['biggest_drop_to']:.1f}%，下降 {stats['biggest_drop_pp']:.1f} 个百分点。
    </p>
    <img src="{_img_data_uri(chart_paths['dumbbell'])}" alt="降幅最大国家哑铃图">
    {_table(["国家", "基准年", "基准值（%）", "结束年", "结束值（%）", "变化（pp）"],
            change_rows, {1, 2, 3, 4, 5},
            "表 2：长期降幅最大的 10 个国家（变化为负表示下降）")}
  </section>

  <section class="notes">
    <h2>数据与方法说明</h2>
    <ul>
      <li>数据来源：Our World in Data，原始指标为 World Bank Poverty and Inequality Platform
        （PIP）的口径，单位为人均每天生活费低于 3 美元（2017 年 PPP）的人口占比；
        人口数据来自 World Bank（SP.POP.TOTL）。</li>
      <li>原始文件混有 World Bank 区域汇总（如 “Sub-Saharan Africa (WB)”）和城乡拆分
        （如 “China (rural)”），分析前已剔除，只保留 171 个国家层面序列。</li>
      <li>面板不平衡：各国调查年份不同，{ref_year} 年只有 {stats['ref_n']} 国有观测。
        趋势线先在国家内对调查间隔做线性插值（不外推），再按人口加权，
        只保留人口覆盖率 80% 以上、每年至少 50 国的年份；曲线是估计值，不是逐年实测。</li>
      <li>Taiwan、Palestine、Nauru 缺少可对齐的 World Bank 人口数据，不计入加权趋势；
        国家排名与长期变化仍使用其贫困数据。</li>
      <li>长期变化两端各取目标年 ±2 年内最近的实测值（约 1990 年与
        {stats['change_end_year']} 年），因此各年数字是实测而非插值；
        没有落在窗口内观测的国家不参与排名。</li>
      <li>本报告为描述性分析，不构成因果结论。</li>
    </ul>
  </section>

  <footer>
    数据：<a href="https://ourworldindata.org/poverty" target="_blank" rel="noopener">Our World in Data</a>
    · 分析代码：Python + pandas + matplotlib · 生成于 {generated}
  </footer>
</main>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_doc, encoding="utf-8")
    return out_path
