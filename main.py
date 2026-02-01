"""程序入口：运行仿真/分析并生成图表。"""

import math
import os

import matplotlib.pyplot as plt
import pandas as pd

from config import CONFIG
from analysis import analyze_scenario_A_ports, analyze_scenario_B_uncertainty
from models import HybridSystem
from optimization import run_pareto_analysis
from robustness import run_monte_carlo_simulation, run_sensitivity_analysis
from simulation import run_simulation
from visualize import (
    plot_annual_throughput,
    plot_cumulative_delivery,
    plot_elevator_growth_comparison,
    plot_hybrid_cost_composition,
    plot_hybrid_mix_over_time,
    plot_robustness_boxplot,
    plot_sensitivity_tornado,
    plot_opex_decay_comparison,
    plot_pareto_frontier,
    plot_rocket_growth,
    plot_scenario_A_breakdown,
    plot_scenario_B_uncertainty,
    plot_tco_comparison,
)


def _print_metrics(df, target_mass: float) -> None:
    """打印每个方案的完成年份与总成本。"""
    # 打印各方案的完成年份与总成本。
    for scenario in df["Scenario"].unique():
        data = df[df["Scenario"] == scenario]
        completion_rows = data[data["Cumulative_Mass"] >= target_mass]
        completion_year = (
            int(completion_rows["Year"].iloc[0]) if not completion_rows.empty else None
        )
        total_cost = data["TCO"].sum()

        if completion_year is None:
            print(f"{scenario}: Completion Year = Not completed, Total Cost = {total_cost:,.0f}")
        else:
            print(f"{scenario}: Completion Year = {completion_year}, Total Cost = {total_cost:,.0f}")


def _select_recommended_intensity(df_pareto: pd.DataFrame) -> float:
    """??????????????????"""
    # ???????????????????????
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

    years = df_clean["Completion_Year"]
    costs = df_clean["Total_TCO"]
    year_norm = (years - years.min()) / max(1.0, years.max() - years.min())
    cost_norm = (costs - costs.min()) / max(1.0, costs.max() - costs.min())
    score = year_norm + cost_norm
    return float(df_clean.loc[score.idxmin(), "Rocket_Intensity"])


def _simulate_hybrid_mix(config, intensity: float, max_years: int = 500) -> pd.DataFrame:
    """
    重新跑混合方案以生成“电梯/火箭”年度分配表。
    用于绘制混合比例随时间变化的图。
    """
    # 重新运行方案C，记录每年电梯/火箭的分配量。
    def strategy(year: int, total_demand: float, elevator_capacity: float, rocket_capacity: float):
        elevator_mass = min(total_demand, elevator_capacity)
        remaining = max(0.0, total_demand - elevator_mass)
        rocket_mass = min(rocket_capacity, remaining * intensity)
        return elevator_mass, rocket_mass

    model = HybridSystem(config, allocation_strategy=strategy)
    target = float(config.target_mbuild_tons)

    rows = []
    year = config.start_year
    cumulative = 0.0

    for _ in range(max_years):
        remaining = max(0.0, target - cumulative)
        if remaining <= 0.0:
            break

        elevator_mass, rocket_mass = model.allocate_demand(remaining, year=year)
        delivered = elevator_mass + rocket_mass
        cumulative += delivered

        rows.append(
            {
                "Year": year,
                "Elevator_Mass": elevator_mass,
                "Rocket_Mass": rocket_mass,
            }
        )

        if delivered <= 0.0 and remaining > 0.0:
            break

        year += 1

    return pd.DataFrame(rows).set_index("Year")


def _build_elevator_growth_df(config, end_year: int) -> pd.DataFrame:
    params = config.scenario_a
    years = list(range(config.start_year, end_year + 1))
    linear = []
    logistic = []
    for year in years:
        t = year - config.start_year
        growth = 1.0 + params.growth_rate_beta * t
        growth_factor = min(growth, params.max_growth_factor)
        linear_capacity = params.base_capacity_tons_per_year * growth_factor
        logistic_capacity = params.logistic_L / (
            1.0 + math.exp(-params.logistic_k * (t - params.logistic_t0))
        )
        linear.append(linear_capacity)
        logistic.append(logistic_capacity)
    return pd.DataFrame(
        {"Year": years, "Linear_Capacity": linear, "Logistic_Capacity": logistic}
    ).set_index("Year")


def _build_rocket_growth_df(config, end_year: int) -> pd.DataFrame:
    params = config.scenario_b
    years = list(range(config.start_year, end_year + 1))
    logistic = []
    for year in years:
        logistic_capacity = params.logistic_L / (
            1.0 + math.exp(-params.logistic_k * (year - params.logistic_t0))
        )
        logistic.append(logistic_capacity)
    return pd.DataFrame({"Year": years, "Logistic_Capacity": logistic}).set_index("Year")


def _build_opex_decay_df(config, end_year: int) -> pd.DataFrame:
    years = list(range(config.start_year, end_year + 1))
    elev_k = config.scenario_a.opex_decay_k
    rock_k = config.scenario_b.opex_decay_k
    elev_floor = config.scenario_a.opex_decay_floor_factor
    rock_floor = config.scenario_b.opex_decay_floor_factor
    elevator_unit = []
    elevator_maint = []
    rocket_launch = []
    rocket_maint = []
    for year in years:
        t = year - config.start_year
        elev_decay = max(math.exp(-elev_k * t), elev_floor)
        rock_decay = max(math.exp(-rock_k * t), rock_floor)
        elevator_unit.append(
            (config.scenario_a.c_lift_per_ton + config.scenario_a.c_transfer_per_ton) * elev_decay
        )
        elevator_maint.append(config.scenario_a.fixed_maintain_per_year)
        rocket_launch.append(
            (config.scenario_b.cost_per_launch / config.scenario_b.tons_per_launch_max) * rock_decay
        )
        rocket_maint.append(config.scenario_b.site_maintenance_per_year)
    return pd.DataFrame(
        {
            "Year": years,
            "Elevator_UnitCost": elevator_unit,
            "Elevator_MaintCost": elevator_maint,
            "Rocket_LaunchCost": rocket_launch,
            "Rocket_MaintCost": rocket_maint,
        }
    ).set_index("Year")


def _save_plot(ax: plt.Axes, filename: str) -> None:
    """保存图像到文件，并关闭画布释放内存。"""
    # 保存单张图并关闭，避免内存累积。
    fig = ax.figure
    fig.tight_layout()
    fig.savefig(filename, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    """主入口：运行仿真、分析并保存所有图表。"""
    # 主流程：跑仿真、分析、输出图片。
    df = run_simulation(CONFIG)
    target = float(CONFIG.target_mbuild_tons)

    _print_metrics(df, target)

    df_ports = analyze_scenario_A_ports(CONFIG)
    df_uncertainty = analyze_scenario_B_uncertainty(CONFIG)
    df_pareto = run_pareto_analysis(CONFIG)
    recommended_intensity = _select_recommended_intensity(df_pareto)
    df_hybrid_mix = _simulate_hybrid_mix(CONFIG, intensity=recommended_intensity)
    df_growth = _build_elevator_growth_df(CONFIG, end_year=2100)
    df_rocket_growth = _build_rocket_growth_df(CONFIG, end_year=2100)
    df_opex_decay = _build_opex_decay_df(CONFIG, end_year=2200)
    df_sensitivity = run_sensitivity_analysis(CONFIG)
    df_monte_carlo = run_monte_carlo_simulation(CONFIG, n_runs=100)

    # 确保输出目录存在。
    os.makedirs("outputs", exist_ok=True)

    _save_plot(
        plot_cumulative_delivery(df, target_mass=target),
        os.path.join("outputs", "cumulative_delivery.png"),
    )
    _save_plot(
        plot_annual_throughput(df),
        os.path.join("outputs", "annual_throughput.png"),
    )
    _save_plot(
        plot_hybrid_cost_composition(df),
        os.path.join("outputs", "hybrid_cost_composition.png"),
    )
    _save_plot(
        plot_tco_comparison(df),
        os.path.join("outputs", "tco_comparison.png"),
    )
    _save_plot(
        plot_elevator_growth_comparison(df_growth),
        os.path.join("outputs", "elevator_growth_comparison.png"),
    )
    _save_plot(
        plot_rocket_growth(df_rocket_growth),
        os.path.join("outputs", "rocket_growth_logistic.png"),
    )
    _save_plot(
        plot_opex_decay_comparison(df_opex_decay),
        os.path.join("outputs", "opex_decay_comparison.png"),
    )
    _save_plot(
        plot_sensitivity_tornado(df_sensitivity),
        os.path.join("outputs", "sensitivity_tornado.png"),
    )
    _save_plot(
        plot_robustness_boxplot(df_monte_carlo, metric="Completion_Year"),
        os.path.join("outputs", "robustness_boxplot.png"),
    )
    _save_plot(
        plot_scenario_A_breakdown(df_ports),
        os.path.join("outputs", "scenario_a_ports.png"),
    )
    _save_plot(
        plot_scenario_B_uncertainty(df_uncertainty),
        os.path.join("outputs", "scenario_b_uncertainty.png"),
    )
    _save_plot(
        plot_pareto_frontier(df_pareto),
        os.path.join("outputs", "pareto_frontier.png"),
    )
    _save_plot(
        plot_hybrid_mix_over_time(df_hybrid_mix),
        os.path.join("outputs", "hybrid_mix_over_time.png"),
    )


if __name__ == "__main__":
    main()
