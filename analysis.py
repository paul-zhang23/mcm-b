from __future__ import annotations

"""专项分析：方案A港口分配、方案B参数不确定性。"""

from typing import Dict, List

import pandas as pd

from config import SimulationConfig
from models import ElevatorSystem, RocketSystem


def analyze_scenario_A_ports(config: SimulationConfig, max_years: int = 500) -> pd.DataFrame:
    """
    方案A：输出“每年各港口的运输量”时间序列。

    返回索引为 Year 的 DataFrame：
    - Port_1 / Port_2 / Port_3
    - Annual_Mass / Cumulative_Mass
    """
    # 仅运行方案A，并把年运输量拆分到 3 个港口。
    # 目的：观察每个港口的贡献随时间如何变化。
    model = ElevatorSystem(config)
    target = float(config.target_mbuild_tons)

    rows: List[Dict[str, float | int]] = []
    year = config.start_year
    cumulative = 0.0

    for _ in range(max_years):
        # Step 1：标准逐年交付逻辑（剩余->运力->交付）。
        remaining = max(0.0, target - cumulative)
        capacity = max(0.0, float(model.get_capacity(year)))
        annual_delivered = min(capacity, remaining)

        # Step 2：按配置权重分配到各港口。
        ports = model.allocate_ports(annual_delivered)
        cumulative += annual_delivered

        rows.append(
            {
                "Year": year,
                "Port_1": ports["Port_1"],
                "Port_2": ports["Port_2"],
                "Port_3": ports["Port_3"],
                "Annual_Mass": annual_delivered,
                "Cumulative_Mass": cumulative,
            }
        )

        # 停止条件：达到目标或运力为0无法推进。
        if cumulative >= target:
            break
        if annual_delivered <= 0.0 and remaining > 0.0:
            break
        year += 1

    # 以 Year 作为索引，便于直接画堆叠图。
    return pd.DataFrame(rows).set_index("Year")


def analyze_scenario_B_uncertainty(
    config: SimulationConfig,
    max_years: int = 500,
    optimistic_payload: float = 150.0,
    conservative_payload: float = 100.0,
    optimistic_sites: int | None = None,
    conservative_sites: int = 5,
) -> pd.DataFrame:
    """
    方案B：不确定性分析（载荷/站点数）。

    返回索引为 Year 的 DataFrame：
    - Optimistic_CumMass：乐观累计量
    - Conservative_CumMass：保守累计量
    """
    # 比较“乐观/保守”两种火箭参数的累计交付差异。
    # 乐观：更大载荷/更多站点；保守：更小载荷/更少站点。
    model = RocketSystem(config)
    target = float(config.target_mbuild_tons)

    rows: List[Dict[str, float | int]] = []
    year = config.start_year
    cum_opt = 0.0
    cum_cons = 0.0

    for _ in range(max_years):
        # Step 1：各分支的剩余需求。
        opt_remaining = max(0.0, target - cum_opt)
        cons_remaining = max(0.0, target - cum_cons)

        # Step 2：计算两种假设下的年运力。
        opt_capacity = max(
            0.0,
            float(
                model.get_capacity(
                    year,
                    payload_per_launch=optimistic_payload,
                    active_sites=optimistic_sites,
                )
            ),
        )
        cons_capacity = max(
            0.0,
            float(
                model.get_capacity(
                    year,
                    payload_per_launch=conservative_payload,
                    active_sites=conservative_sites,
                )
            ),
        )

        # Step 3：每年尽可能交付（受运力限制）。
        opt_annual = min(opt_capacity, opt_remaining)
        cons_annual = min(cons_capacity, cons_remaining)

        # Step 4：累计更新。
        cum_opt += opt_annual
        cum_cons += cons_annual

        rows.append(
            {
                "Year": year,
                "Optimistic_CumMass": cum_opt,
                "Conservative_CumMass": cum_cons,
            }
        )

        # 停止条件：两条路径都完成，或运力为0无法推进。
        if cum_opt >= target and cum_cons >= target:
            break

        if opt_annual <= 0.0 and cons_annual <= 0.0 and (opt_remaining > 0.0 or cons_remaining > 0.0):
            break

        year += 1

    # 以 Year 作为索引，便于画置信区间带。
    return pd.DataFrame(rows).set_index("Year")
