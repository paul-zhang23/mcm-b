"""场景A/B/C主仿真流程：逐年推进并记录成本与产能。"""

from __future__ import annotations

from typing import Dict, List

import pandas as pd

from config import SimulationConfig
from models import ElevatorSystem, HybridSystem, RocketSystem
from models.base import TransportSystem


def run_simulation(config: SimulationConfig, max_years: int = 500) -> pd.DataFrame:
    """逐年推进三种方案的仿真。

    返回的 DataFrame 包含：
    - Year：年份
    - Scenario：方案名称
    - Annual_Mass：当年交付量
    - Cumulative_Mass：累计交付量
    - OPEX / TCO：当年成本
    - Capacity：当年运力
    - OPEX_*：成本拆分项（用于堆叠图）
    """
    # 初始化三个情景模型（A=电梯，B=火箭，C=混合）
    scenarios: dict[str, TransportSystem] = {
        "Scenario A": ElevatorSystem(config),
        "Scenario B": RocketSystem(config),
        "Scenario C": HybridSystem(config),
    }

    rows: List[Dict[str, float | int | str]] = []
    target = float(config.target_mbuild_tons)

    # 各场景独立累计（互不影响），循环结束条件相同。
    for name, model in scenarios.items():
        year = config.start_year
        cumulative = 0.0

        for _ in range(max_years):
            # Step 1：计算剩余需求（总目标 - 已完成）。
            remaining = max(0.0, target - cumulative)

            # Step 2：使用统一接口获取运输量和成本
            delivered, tco, breakdown = model.get_mass_and_cost(year, remaining)
            capacity = model.get_capacity(year)
            opex = model.calculate_opex(year, delivered)

            # Step 3：累计交付更新。
            cumulative += delivered

            # Step 4：记录该年结果。
            rows.append(
                {
                    "Year": year,
                    "Scenario": name,
                    "Annual_Mass": delivered,
                    "Cumulative_Mass": cumulative,
                    "OPEX": opex,
                    "TCO": tco,
                    "Capacity": capacity,
                    "OPEX_Lift": breakdown["lift"],
                    "OPEX_Transfer": breakdown["transfer"],
                    "OPEX_Rocket": breakdown["rocket"],
                    "OPEX_Fixed": breakdown["fixed"],
                }
            )

            # 停止条件1：达到目标总量。
            if cumulative >= target:
                break

            # 停止条件2：本年交付为0且仍有需求（避免死循环）。
            if delivered <= 0.0 and remaining > 0.0:
                break

            year += 1

    # 返回整洁数据表用于后续绘图/分析（列顺序固定）。
    columns = [
        "Year",
        "Scenario",
        "Annual_Mass",
        "Cumulative_Mass",
        "OPEX",
        "TCO",
        "Capacity",
        "OPEX_Lift",
        "OPEX_Transfer",
        "OPEX_Rocket",
        "OPEX_Fixed",
    ]
    return pd.DataFrame(rows, columns=columns)
