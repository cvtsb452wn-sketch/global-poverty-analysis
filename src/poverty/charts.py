"""图表生成（matplotlib，输出 PNG）。

配色取自经过对比度与色盲安全校验的参考色板：
蓝色 #257de0（主色）、浅蓝 #84b9f3（次要）、灰色 #666666（辅助文字）、
发丝线 #e7e7e7（网格）。
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd

PRIMARY = "#257de0"
PRIMARY_LIGHT = "#84b9f3"
INK = "#191919"
INK_SECONDARY = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"

_FONT_CANDIDATES = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]


def _set_style() -> None:
    installed = {f.name for f in font_manager.fontManager.ttflist}
    font = next((f for f in _FONT_CANDIDATES if f in installed), "DejaVu Sans")
    plt.rcParams.update(
        {
            "font.sans-serif": [font],
            "axes.unicode_minus": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": AXIS,
            "axes.labelcolor": INK_SECONDARY,
            "text.color": INK,
            "xtick.color": INK_SECONDARY,
            "ytick.color": INK_SECONDARY,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "grid.linestyle": "-",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 160,
            "savefig.dpi": 160,
            "savefig.bbox": "tight",
        }
    )


def _title(ax: plt.Axes, title: str, subtitle: str) -> None:
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", pad=26)
    ax.text(
        0, 1.02, subtitle, transform=ax.transAxes, fontsize=10,
        color=INK_SECONDARY, ha="left", va="bottom",
    )


def _save(fig: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def chart_trend(trend: pd.DataFrame, path: Path) -> None:
    """全球贫困率长期趋势：单序列折线，只标注端点。"""
    _set_style()
    fig, ax = plt.subplots(figsize=(10, 5.2))

    ax.plot(trend["year"], trend["mean_share"], color=PRIMARY, linewidth=2,
            solid_capstyle="round", zorder=3)
    last = trend.iloc[-1]
    ax.scatter([last["year"]], [last["mean_share"]], s=42, color=PRIMARY,
               edgecolor="white", linewidth=1.5, zorder=4)
    ax.annotate(
        f"{last['mean_share']:.1f}%",
        xy=(last["year"], last["mean_share"]),
        xytext=(8, 8), textcoords="offset points",
        fontsize=11, fontweight="bold", color=INK,
    )

    first = trend.iloc[0]
    ax.annotate(
        f"{first['mean_share']:.1f}%",
        xy=(first["year"], first["mean_share"]),
        xytext=(6, 10), textcoords="offset points",
        fontsize=10, color=INK_SECONDARY,
    )

    _title(
        ax,
        "全球每天生活费低于 3 美元的人口占比持续下降",
        f"{int(first['year'])}–{int(last['year'])}，人口加权；"
        f"各年覆盖约 {trend['coverage'].min():.0%} 以上相关人口",
    )
    ax.set_ylabel("人口占比（%）")
    ax.set_xlabel("")
    ax.set_ylim(0, max(trend["mean_share"].max() * 1.25, 5))
    ax.margins(x=0.02)
    ax.xaxis.grid(False)
    _save(fig, path)


def chart_top10(snapshot: pd.DataFrame, year: int, path: Path) -> None:
    """参考年贫困率最高的 10 国：单色横向条形图。"""
    _set_style()
    top = snapshot.head(10).sort_values("share")  # 升序绘制，最大值在顶部

    fig, ax = plt.subplots(figsize=(10, 5.6))
    bars = ax.barh(top["country"], top["share"], height=0.62, color=PRIMARY, zorder=3)

    for bar, value in zip(bars, top["share"]):
        ax.text(
            value, bar.get_y() + bar.get_height() / 2, f"  {value:.1f}%",
            va="center", ha="left", fontsize=10.5, fontweight="bold", color=INK,
        )

    _title(
        ax,
        f"{year} 年贫困率最高的 10 个国家",
        f"按每天生活费低于 3 美元的人口占比排序；覆盖 {len(snapshot)} 个国家",
    )
    ax.set_xlabel("人口占比（%）")
    ax.set_xlim(0, top["share"].max() * 1.18)
    ax.xaxis.grid(True)
    ax.yaxis.grid(False)
    ax.tick_params(axis="y", length=0, labelsize=10.5)
    ax.spines["left"].set_visible(False)
    _save(fig, path)


def chart_dumbbell(change: pd.DataFrame, path: Path, top_n: int = 8) -> None:
    """降幅最大的国家：起点—终点哑铃图，两种蓝色深浅区分两个时点。"""
    _set_style()
    d = change.head(top_n).iloc[::-1]  # 降幅最大在最上方
    end_year = int(d["year_end"].median())

    fig, ax = plt.subplots(figsize=(10, 6.0))
    y = range(len(d))
    ax.hlines(y, d["share_base"], d["share_end"], color=AXIS, linewidth=2, zorder=2)
    ax.scatter(d["share_base"], y, s=64, color=PRIMARY_LIGHT, edgecolor="white",
               linewidth=1.5, zorder=3, label="1990 年前后")
    ax.scatter(d["share_end"], y, s=64, color=PRIMARY, edgecolor="white",
               linewidth=1.5, zorder=3, label=f"{end_year} 年前后")

    for yi, (_, row) in zip(y, d.iterrows()):
        ax.text(
            row["share_end"], yi + 0.26,
            f"{row['share_end']:.1f}%",
            va="bottom", ha="center", fontsize=9.5, color=INK,
            path_effects=[pe.withStroke(linewidth=3, foreground="white")],
        )

    ax.set_yticks(list(y))
    ax.set_yticklabels(d["country"], fontsize=10.5)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.xaxis.grid(True)
    ax.yaxis.grid(False)
    ax.set_xlabel("人口占比（%）")
    ax.set_xlim(-2, max(d["share_base"].max(), d["share_end"].max()) * 1.08)
    ax.set_ylim(-0.7, len(d) - 0.3)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2,
              frameon=False, fontsize=9.5, handletextpad=0.5)

    _title(
        ax,
        "这些国家的贫困率降幅最大",
        f"按变化百分点排序，展示降幅最大的 {len(d)} 国；"
        f"两端各取约 1990 年与 {end_year} 年前后的最近观测",
    )
    _save(fig, path)
