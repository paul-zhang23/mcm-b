"""可视化基础：公共样式和工具函数。"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Callable, Generator

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.ticker import FuncFormatter


def ensure_style() -> None:
    """全局风格设置，保证统一与专业视觉。"""
    sns.set_theme(style="whitegrid")


def get_palette(n: int) -> list:
    """蓝色系配色方案。

    颜色列表：
    - #00295F（深蓝）
    - #2A68AB（中蓝）
    - #BFD1F4（浅蓝）

    超过3个颜色时循环使用。
    """
    blue_palette = ["#00295F", "#2A68AB", "#BFD1F4"]
    # 循环使用颜色以支持超过3个的情况
    return [blue_palette[i % len(blue_palette)] for i in range(n)]


def get_year_values(df: pd.DataFrame) -> pd.Series:
    """支持两种数据格式：Year 为索引或 Year 为列。"""
    return df.index if df.index.name == "Year" else df["Year"]


@contextmanager
def plot_context(figsize: tuple[float, float] = (9, 5)) -> Generator[plt.Axes, None, None]:
    """统一图表上下文管理器。

    自动设置样式、创建图表、隐藏顶部和右侧边框。
    """
    ensure_style()
    fig, ax = plt.subplots(figsize=figsize)
    try:
        yield ax
    finally:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()


def save_plot(ax: plt.Axes, filename: str | None = None, dpi: int = 300) -> plt.Axes:
    """保存图像到文件，并关闭画布释放内存。

    Args:
        ax: 图表坐标轴
        filename: 保存路径，为None则不保存
        dpi: 图像分辨率

    Returns:
        输入的ax对象（支持链式调用）
    """
    if filename:
        fig = ax.figure
        fig.savefig(filename, dpi=dpi, bbox_inches="tight")
        plt.close(fig)
    return ax


# 格式化函数
def format_billions(x: float, pos: int | None = None) -> str:
    """Y轴格式化：显示为 $X.XB"""
    return f"${x/1e9:.1f}B"


def format_trillions(x: float, pos: int | None = None) -> str:
    """Y轴格式化：显示为 $X.XT"""
    return f"${x/1e12:.2f}T"


def format_millions(x: float, pos: int | None = None) -> str:
    """Y轴格式化：显示为 X.XM"""
    return f"{x/1e6:.0f}M"


def format_millions_1f(x: float, pos: int | None = None) -> str:
    """Y轴格式化：显示为 X.XM（保留1位小数）"""
    return f"{x/1e6:.1f}M"


def format_currency_raw(x: float, pos: int | None = None) -> str:
    """Y轴格式化：显示为原始货币格式"""
    return f"${x:,.0f}"


# 获取格式化的formatter对象
def billions_formatter() -> FuncFormatter:
    return FuncFormatter(format_billions)


def trillions_formatter() -> FuncFormatter:
    return FuncFormatter(format_trillions)


def millions_formatter() -> FuncFormatter:
    return FuncFormatter(format_millions)


def millions_1f_formatter() -> FuncFormatter:
    return FuncFormatter(format_millions_1f)
