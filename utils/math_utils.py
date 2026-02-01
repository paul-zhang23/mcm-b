"""数学工具函数：knee点算法、衰减计算等。"""

from __future__ import annotations

import math
from typing import Sequence

import pandas as pd


def normalized_distance_to_line(
    x_values: Sequence[float], y_values: Sequence[float]
) -> list[float]:
    """计算各点到首尾连线的垂直距离（用于knee点算法）。

    Args:
        x_values: x坐标序列
        y_values: y坐标序列

    Returns:
        各点到连线的距离列表
    """
    if len(x_values) < 2 or len(y_values) < 2:
        return [0.0] * len(x_values)

    # 归一化
    x_min, x_max = min(x_values), max(x_values)
    y_min, y_max = min(y_values), max(y_values)

    x_range = max(1.0, x_max - x_min)
    y_range = max(1.0, y_max - y_min)

    x_norm = [(x - x_min) / x_range for x in x_values]
    y_norm = [(y - y_min) / y_range for y in y_values]

    # 首尾点
    x1, y1 = x_norm[0], y_norm[0]
    x2, y2 = x_norm[-1], y_norm[-1]

    # 直线方程: (y2-y1)*x - (x2-x1)*y + x2*y1 - y2*x1 = 0
    denom = math.sqrt((y2 - y1) ** 2 + (x2 - x1) ** 2)
    if denom == 0:
        return [0.0] * len(x_values)

    distances = [
        abs((y2 - y1) * xn - (x2 - x1) * yn + x2 * y1 - y2 * x1) / denom
        for xn, yn in zip(x_norm, y_norm)
    ]
    return distances


def find_knee_point(
    df: pd.DataFrame, x_col: str, y_col: str, index_col: str
) -> float:
    """从DataFrame中找到knee点（距离连线最远的点）。

    Args:
        df: 包含Pareto前沿数据的DataFrame
        x_col: x轴列名（如'Completion_Year'）
        y_col: y轴列名（如'Total_TCO'）
        index_col: 返回值的列名（如'Rocket_Intensity'）

    Returns:
        knee点对应的索引值
    """
    df_clean = df.dropna(subset=[x_col, y_col]).copy()
    if df_clean.empty:
        return 0.5

    df_clean = df_clean.sort_values(x_col)
    x_values = df_clean[x_col].tolist()
    y_values = df_clean[y_col].tolist()

    distances = normalized_distance_to_line(x_values, y_values)
    max_idx = distances.index(max(distances))
    return float(df_clean.iloc[max_idx][index_col])


def apply_decay(t: int, decay_k: float, floor: float) -> float:
    """计算指数衰减值。

    Args:
        t: 时间偏移（年）
        decay_k: 衰减系数
        floor: 衰减下界

    Returns:
        max(exp(-k*t), floor)
    """
    return max(math.exp(-decay_k * t), floor)


def calculate_port_weights(weights: list[float] | None) -> list[float]:
    """计算归一化的港口权重。

    Args:
        weights: 原始权重列表，应为3个元素

    Returns:
        归一化后的3个权重，总和为1
    """
    if weights is None or len(weights) != 3:
        return [1.0 / 3.0] * 3

    total = sum(weights)
    if total <= 0:
        return [1.0 / 3.0] * 3

    return [w / total for w in weights]
