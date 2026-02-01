from __future__ import annotations

import random
from dataclasses import replace
from typing import Dict, List, Tuple

import pandas as pd

from config import SimulationConfig
from models import ElevatorSystem, HybridSystem, RocketSystem
from optimization import run_pareto_analysis


def _make_intensity_strategy(intensity: float):
    def strategy(year: int, total_demand: float, elevator_capacity: float, rocket_capacity: float):
        # 电梯优先，火箭承担“剩余需求”的一定比例
        elevator_mass = min(total_demand, elevator_capacity)
        remaining = max(0.0, total_demand - elevator_mass)
        rocket_target = remaining * intensity
        rocket_mass = min(rocket_capacity, rocket_target)
        return elevator_mass, rocket_mass

    return strategy


def _knee_intensity(df_pareto: pd.DataFrame) -> float:
    df_clean = df_pareto.dropna(subset=["Completion_Year", "Total_TCO"]).copy()
    if df_clean.empty:
        return 0.5

    df_clean = df_clean.sort_values("Completion_Year")
    years = df_clean["Completion_Year"]
    costs = df_clean["Total_TCO"]

    year_norm = (years - years.min()) / max(1.0, years.max() - years.min())
    cost_norm = (costs - costs.min()) / max(1.0, costs.max() - costs.min())

    x1, y1 = float(year_norm.iloc[0]), float(cost_norm.iloc[0])
    x2, y2 = float(year_norm.iloc[-1]), float(cost_norm.iloc[-1])
    denom = ((y2 - y1) ** 2 + (x2 - x1) ** 2) ** 0.5
    if denom == 0:
        return float(df_clean.iloc[0]["Rocket_Intensity"])

    distances = (
        (y2 - y1) * year_norm - (x2 - x1) * cost_norm + x2 * y1 - y2 * x1
    ).abs() / denom
    return float(df_clean.loc[distances.idxmax(), "Rocket_Intensity"])


def _simulate_scenario(
    config: SimulationConfig, scenario: str, intensity: float | None = None, max_years: int = 500
) -> Tuple[int | None, float]:
    target = float(config.target_mbuild_tons)

    if scenario == "Scenario A":
        model = ElevatorSystem(config)
    elif scenario == "Scenario B":
        model = RocketSystem(config)
    else:
        strategy = _make_intensity_strategy(intensity or 0.5)
        model = HybridSystem(config, allocation_strategy=strategy)

    year = config.start_year
    cumulative = 0.0
    total_tco = 0.0
    completion_year = None

    for _ in range(max_years):
        remaining = max(0.0, target - cumulative)
        if remaining <= 0.0:
            completion_year = year - 1
            break

        if isinstance(model, HybridSystem):
            elevator_mass, rocket_mass = model.allocate_demand(remaining, year=year)
            annual_delivered = elevator_mass + rocket_mass
            total_tco += model.elevator.calculate_tco(year, elevator_mass)
            total_tco += model.rocket.calculate_tco(year, rocket_mass)
        else:
            capacity = max(0.0, float(model.get_capacity(year)))
            annual_delivered = min(capacity, remaining)
            total_tco += model.calculate_tco(year, annual_delivered)

        cumulative += annual_delivered

        if cumulative >= target:
            completion_year = year
            break

        if annual_delivered <= 0.0 and remaining > 0.0:
            break

        year += 1

    return completion_year, total_tco


def _replace_config(config: SimulationConfig, scenario_a_kwargs=None, scenario_b_kwargs=None) -> SimulationConfig:
    scenario_a_kwargs = scenario_a_kwargs or {}
    scenario_b_kwargs = scenario_b_kwargs or {}
    new_a = replace(config.scenario_a, **scenario_a_kwargs)
    new_b = replace(config.scenario_b, **scenario_b_kwargs)
    return replace(config, scenario_a=new_a, scenario_b=new_b)


def run_sensitivity_analysis(config: SimulationConfig) -> pd.DataFrame:
    """
    单因素敏感性分析（One-at-a-time）。
    返回用于 Tornado 图的数据表。
    """
    recommended_intensity = _knee_intensity(run_pareto_analysis(config))
    base_time, base_tco = _simulate_scenario(
        config, "Scenario C", intensity=recommended_intensity
    )

    rows: List[Dict[str, float | int | str]] = []

    def record(param_name, base_val, low_val, high_val, low_cfg, high_cfg):
        low_time, low_tco = _simulate_scenario(
            low_cfg, "Scenario C", intensity=recommended_intensity
        )
        high_time, high_tco = _simulate_scenario(
            high_cfg, "Scenario C", intensity=recommended_intensity
        )
        rows.append(
            {
                "Parameter": param_name,
                "Metric": "TCO",
                "Base_Value": base_val,
                "Low_Value": low_val,
                "High_Value": high_val,
                "Delta_Low": (low_tco - base_tco) if base_tco is not None else None,
                "Delta_High": (high_tco - base_tco) if base_tco is not None else None,
            }
        )
        rows.append(
            {
                "Parameter": param_name,
                "Metric": "Time",
                "Base_Value": base_val,
                "Low_Value": low_val,
                "High_Value": high_val,
                "Delta_Low": (low_time - base_time) if base_time is not None else None,
                "Delta_High": (high_time - base_time) if base_time is not None else None,
            }
        )

    # Scenario A: growth_rate_beta (+/-20%)
    base = config.scenario_a.growth_rate_beta
    low = base * 0.8
    high = base * 1.2
    record(
        "A: growth_rate_beta",
        base,
        low,
        high,
        _replace_config(config, scenario_a_kwargs={"growth_rate_beta": low}),
        _replace_config(config, scenario_a_kwargs={"growth_rate_beta": high}),
    )

    # Scenario A: base_capacity (+/-20%)
    base = config.scenario_a.base_capacity_tons_per_year
    low = int(round(base * 0.8))
    high = int(round(base * 1.2))
    record(
        "A: base_capacity",
        base,
        low,
        high,
        _replace_config(config, scenario_a_kwargs={"base_capacity_tons_per_year": low}),
        _replace_config(config, scenario_a_kwargs={"base_capacity_tons_per_year": high}),
    )

    # Scenario B: max_launches (+/-20%)
    base = config.scenario_b.max_launches_per_site_per_year
    low = max(1, int(round(base * 0.8)))
    high = max(1, int(round(base * 1.2)))
    record(
        "B: max_launches",
        base,
        low,
        high,
        _replace_config(config, scenario_b_kwargs={"max_launches_per_site_per_year": low}),
        _replace_config(config, scenario_b_kwargs={"max_launches_per_site_per_year": high}),
    )

    # Scenario B: cost_per_launch (+/-20%)
    base = config.scenario_b.cost_per_launch
    low = base * 0.8
    high = base * 1.2
    record(
        "B: cost_per_launch",
        base,
        low,
        high,
        _replace_config(config, scenario_b_kwargs={"cost_per_launch": low}),
        _replace_config(config, scenario_b_kwargs={"cost_per_launch": high}),
    )

    # Scenario B: payload (+/-10%) -> apply to both min and max
    base = config.scenario_b.tons_per_launch_max
    low = max(1, int(round(base * 0.9)))
    high = max(1, int(round(base * 1.1)))
    low_min = max(1, int(round(config.scenario_b.tons_per_launch_min * 0.9)))
    high_min = max(1, int(round(config.scenario_b.tons_per_launch_min * 1.1)))
    record(
        "B: payload",
        base,
        low,
        high,
        _replace_config(
            config,
            scenario_b_kwargs={"tons_per_launch_min": low_min, "tons_per_launch_max": low},
        ),
        _replace_config(
            config,
            scenario_b_kwargs={"tons_per_launch_min": high_min, "tons_per_launch_max": high},
        ),
    )

    return pd.DataFrame(rows)


def run_monte_carlo_simulation(config: SimulationConfig, n_runs: int = 100, seed: int | None = None) -> pd.DataFrame:
    """
    Monte Carlo：同时扰动多个参数（均匀分布 ±15%）。
    返回每次仿真的完成时间与总成本。
    """
    rng = random.Random(seed)
    recommended_intensity = _knee_intensity(run_pareto_analysis(config))

    rows: List[Dict[str, float | int | str]] = []
    scenarios = ["Scenario A", "Scenario B", "Scenario C"]

    for run_id in range(1, n_runs + 1):
        def scale(val: float, pct: float = 0.15) -> float:
            return val * (1.0 + rng.uniform(-pct, pct))

        a_beta = scale(config.scenario_a.growth_rate_beta)
        a_base = max(1, int(round(scale(config.scenario_a.base_capacity_tons_per_year))))
        b_launches = max(1, int(round(scale(config.scenario_b.max_launches_per_site_per_year))))
        b_cost = scale(config.scenario_b.cost_per_launch)
        b_payload_max = max(1, int(round(scale(config.scenario_b.tons_per_launch_max, 0.15))))
        b_payload_min = max(1, int(round(scale(config.scenario_b.tons_per_launch_min, 0.15))))
        if b_payload_min > b_payload_max:
            b_payload_min, b_payload_max = b_payload_max, b_payload_min

        cfg = _replace_config(
            config,
            scenario_a_kwargs={
                "growth_rate_beta": a_beta,
                "base_capacity_tons_per_year": a_base,
            },
            scenario_b_kwargs={
                "max_launches_per_site_per_year": b_launches,
                "cost_per_launch": b_cost,
                "tons_per_launch_min": b_payload_min,
                "tons_per_launch_max": b_payload_max,
            },
        )

        for scenario in scenarios:
            time, tco = _simulate_scenario(
                cfg, scenario, intensity=recommended_intensity
            )
            rows.append(
                {
                    "Run_ID": run_id,
                    "Scenario": scenario,
                    "Completion_Year": time,
                    "Total_TCO": tco,
                }
            )

    return pd.DataFrame(rows)
