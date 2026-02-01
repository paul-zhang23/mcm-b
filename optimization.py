from __future__ import annotations

"""帕累托分析：扫描火箭使用强度，比较时间与成本权衡。"""

from typing import Callable, Dict, List, Tuple

import pandas as pd

from config import SimulationConfig
from models import HybridSystem


def _make_intensity_strategy(intensity: float) -> Callable[[int, float, float, float], Tuple[float, float]]:
    """
    构造一个“火箭强度”策略函数。

    输入：
    - intensity：火箭承担“剩余需求”的比例（0~1）
    输出：
    - (elevator_mass, rocket_mass)
    """
    # 策略含义：先用电梯满足需求，再把“剩余需求”的一部分分配给火箭。
    # intensity 越大，火箭承担的“剩余需求占比”越高。
    # 例如：intensity=0.2 表示“剩余需求的 20% 尝试交给火箭（受火箭运力上限限制）”。
    def strategy(
        year: int, total_demand: float, elevator_capacity: float, rocket_capacity: float
    ) -> Tuple[float, float]:
        # Step 1：电梯先满载（上限为电梯运力）。
        elevator_mass = min(total_demand, elevator_capacity)
        # Step 2：剩余需求交给火箭（但火箭也有运力上限）。
        remaining = max(0.0, total_demand - elevator_mass)
        rocket_target = remaining * intensity
        rocket_mass = min(rocket_capacity, rocket_target)
        return elevator_mass, rocket_mass

    return strategy


def run_pareto_analysis(
    config: SimulationConfig,
    max_years: int = 500,
    rocket_intensities: List[float] | None = None,
) -> pd.DataFrame:
    """
    扫描不同火箭强度，输出帕累托前沿数据。

    返回字段：
    - Strategy_ID：序号
    - Rocket_Intensity：火箭强度
    - Completion_Year：完成年份（整数年）
    - Total_TCO：总成本
    - Max_Annual_Rocket_Launches：峰值年发射次数
    """
    # 默认扫描强度：从“纯电梯”到“高强度火箭”。
    # 可自行传入更密集的序列，以观察曲线细节。
    if rocket_intensities is None:
        rocket_intensities = [0.0, 0.01, 0.02, 0.05, 0.10, 0.15, 0.20, 0.30, 0.50, 0.75, 1.0]

    rows: List[Dict[str, float | int]] = []
    target = float(config.target_mbuild_tons)

    for idx, intensity in enumerate(rocket_intensities):
        # 为该强度创建混合策略并进行模拟。
        strategy = _make_intensity_strategy(intensity)
        model = HybridSystem(config, allocation_strategy=strategy)

        year = config.start_year
        cumulative = 0.0
        total_tco = 0.0
        max_launches = 0
        completion_year = None

        for _ in range(max_years):
            # 当年剩余需求。
            remaining = max(0.0, target - cumulative)
            if remaining <= 0.0:
                completion_year = year - 1
                break

            # 按策略分配电梯/火箭运输量。
            elevator_mass, rocket_mass = model.allocate_demand(remaining, year=year)
            annual_delivered = elevator_mass + rocket_mass

            # 加总年度成本（电梯+火箭）。
            total_tco += model.elevator.calculate_tco(year, elevator_mass)
            total_tco += model.rocket.calculate_tco(year, rocket_mass)
            launches = model.rocket.required_launches(rocket_mass)
            max_launches = max(max_launches, launches)

            # 累计完成量更新。
            cumulative += annual_delivered

            if cumulative >= target:
                completion_year = year
                break

            if annual_delivered <= 0.0 and remaining > 0.0:
                break

            year += 1

        # 记录该策略的关键指标：
        # - Completion_Year：完成年份（整数年）
        # - Total_TCO：全程总成本（按年累加）
        # - Max_Annual_Rocket_Launches：峰值年发射次数
        rows.append(
            {
                "Strategy_ID": idx,
                "Rocket_Intensity": intensity,
                "Completion_Year": completion_year,
                "Total_TCO": total_tco,
                "Max_Annual_Rocket_Launches": max_launches,
            }
        )

    return pd.DataFrame(rows)
