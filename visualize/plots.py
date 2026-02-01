"""绘图工具：用于展示仿真与分析结果。"""

from __future__ import annotations

from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd

from visualize.base import (
    billions_formatter,
    ensure_style,
    format_billions,
    format_millions,
    format_millions_1f,
    format_trillions,
    get_palette,
    get_year_values,
    millions_1f_formatter,
    millions_formatter,
    plot_context,
    save_plot,
    save_plot,
    trillions_formatter,
)


def plot_cumulative_delivery(
    df: pd.DataFrame, target_mass: float, ax: Optional[plt.Axes] = None
) -> plt.Axes:
    """累计交付曲线（S-curve）。"""
    if ax is None:
        with plot_context() as ax:
            _draw_cumulative_delivery(ax, df, target_mass)
        return ax

    _draw_cumulative_delivery(ax, df, target_mass)
    return ax


def _draw_cumulative_delivery(ax: plt.Axes, df: pd.DataFrame, target_mass: float) -> None:
    """绘制累计交付曲线的核心逻辑。"""
    scenarios = list(df["Scenario"].unique())
    colors = get_palette(len(scenarios))

    for idx, scenario in enumerate(scenarios):
        data = df[df["Scenario"] == scenario]
        ax.plot(
            data["Year"],
            data["Cumulative_Mass"],
            label=scenario,
            linewidth=2.4,
            color=colors[idx],
        )
        ax.fill_between(
            data["Year"],
            data["Cumulative_Mass"],
            color=colors[idx],
            alpha=0.08,
        )

    ax.axhline(
        target_mass, color="#2f2f2f", linestyle="--", linewidth=1.2, label="Target (100M)"
    )
    ax.set_title("Cumulative Delivery (S-Curve)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Total Mass (tons)")
    ax.set_ylim(0, target_mass * 1.05)
    ax.grid(True, alpha=0.25)
    ax.yaxis.set_major_formatter(millions_formatter())
    ax.legend()


def plot_annual_throughput(df: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """年度吞吐量曲线。"""
    if ax is None:
        with plot_context() as ax:
            _draw_annual_throughput(ax, df)
        return ax

    _draw_annual_throughput(ax, df)
    return ax


def _draw_annual_throughput(ax: plt.Axes, df: pd.DataFrame) -> None:
    """绘制年度吞吐量的核心逻辑。"""
    scenarios = list(df["Scenario"].unique())
    colors = get_palette(len(scenarios))

    for idx, scenario in enumerate(scenarios):
        data = df[df["Scenario"] == scenario]
        ax.plot(
            data["Year"],
            data["Annual_Mass"],
            label=scenario,
            linewidth=2.4,
            color=colors[idx],
        )
        ax.fill_between(
            data["Year"],
            data["Annual_Mass"],
            color=colors[idx],
            alpha=0.08,
        )

    ax.set_title("Annual Throughput (Capacity Utilization)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Mass per Year (tons)")
    ax.grid(True, alpha=0.25)
    ax.yaxis.set_major_formatter(millions_1f_formatter())
    ax.legend()


def plot_hybrid_cost_composition(df: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """混合方案成本构成（堆叠面积）。"""
    if ax is None:
        with plot_context() as ax:
            _draw_hybrid_cost_composition(ax, df)
        return ax

    _draw_hybrid_cost_composition(ax, df)
    return ax


def _draw_hybrid_cost_composition(ax: plt.Axes, df: pd.DataFrame) -> None:
    """绘制混合方案成本构成的核心逻辑。"""
    hybrid = df[df["Scenario"] == "Scenario C"]
    years = hybrid["Year"]
    lift = hybrid["OPEX_Lift"]
    transfer = hybrid["OPEX_Transfer"]
    rocket = hybrid["OPEX_Rocket"]
    fixed = hybrid["OPEX_Fixed"]

    colors = get_palette(4)
    ax.stackplot(
        years,
        lift,
        transfer,
        rocket,
        fixed,
        labels=["Lift", "Transfer", "Rocket Launch", "Fixed O&M"],
        colors=colors,
        alpha=0.9,
    )
    ax.set_title("Hybrid OPEX Composition (By Cost Driver)")
    ax.set_xlabel("Year")
    ax.set_ylabel("OPEX (USD)")
    ax.grid(True, alpha=0.25)
    ax.yaxis.set_major_formatter(billions_formatter())
    ax.legend(loc="upper left")


def plot_tco_comparison(df: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """各方案总成本对比（柱状图）。"""
    if ax is None:
        with plot_context(figsize=(7, 5)) as ax:
            _draw_tco_comparison(ax, df)
        return ax

    _draw_tco_comparison(ax, df)
    return ax


def _draw_tco_comparison(ax: plt.Axes, df: pd.DataFrame) -> None:
    """绘制TCO对比的核心逻辑。"""
    totals = df.groupby("Scenario", sort=False)["TCO"].sum()
    colors = get_palette(len(totals.index))
    bars = ax.bar(totals.index, totals.values, color=colors, alpha=0.9)

    ax.set_title("Total Cost to Complete (TCO)")
    ax.set_xlabel("Scenario")
    ax.set_ylabel("Total Cost (USD)")
    ax.grid(True, axis="y", alpha=0.25)
    ax.yaxis.set_major_formatter(trillions_formatter())

    for bar, value in zip(bars, totals.values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"${value/1e12:.2f}T",
            ha="center",
            va="bottom",
            fontsize=9,
        )


def plot_elevator_growth_comparison(
    df_growth: pd.DataFrame, ax: Optional[plt.Axes] = None
) -> plt.Axes:
    """展示电梯运力的Logistic增长曲线。"""
    if ax is None:
        with plot_context() as ax:
            _draw_elevator_growth(ax, df_growth)
        return ax

    _draw_elevator_growth(ax, df_growth)
    return ax


def _draw_elevator_growth(ax: plt.Axes, df_growth: pd.DataFrame) -> None:
    """绘制电梯增长曲线的核心逻辑。"""
    years = get_year_values(df_growth)
    colors = get_palette(1)

    ax.plot(
        years,
        df_growth["Logistic_Capacity"],
        label="Logistic",
        color=colors[0],
        linewidth=2.8,
    )
    ax.fill_between(
        years,
        df_growth["Logistic_Capacity"],
        color=colors[0],
        alpha=0.08,
    )

    ymin = float(df_growth["Logistic_Capacity"].min())
    ymax = float(df_growth["Logistic_Capacity"].max())
    pad = max(1.0, (ymax - ymin) * 0.08)
    ax.set_ylim(ymin - pad, ymax + pad)

    ax.set_title("Elevator Capacity Growth (Logistic)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Capacity (tons/year)")
    ax.yaxis.set_major_formatter(millions_1f_formatter())
    ax.grid(True, alpha=0.25)
    ax.legend()


def plot_rocket_growth(df_growth: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """火箭年运力的Logistic增长曲线。"""
    if ax is None:
        with plot_context() as ax:
            _draw_rocket_growth(ax, df_growth)
        return ax

    _draw_rocket_growth(ax, df_growth)
    return ax


def _draw_rocket_growth(ax: plt.Axes, df_growth: pd.DataFrame) -> None:
    """绘制火箭增长曲线的核心逻辑。"""
    years = get_year_values(df_growth)
    colors = get_palette(1)

    ax.plot(
        years,
        df_growth["Logistic_Capacity"],
        label="Logistic (Rocket)",
        color=colors[0],
        linewidth=2.8,
    )
    ax.fill_between(
        years,
        df_growth["Logistic_Capacity"],
        color=colors[0],
        alpha=0.08,
    )

    ymin = float(df_growth["Logistic_Capacity"].min())
    ymax = float(df_growth["Logistic_Capacity"].max())
    pad = max(1.0, (ymax - ymin) * 0.08)
    ax.set_ylim(ymin - pad, ymax + pad)

    ax.set_title("Rocket Capacity Growth (Logistic)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Capacity (tons/year)")
    ax.yaxis.set_major_formatter(millions_1f_formatter())
    ax.grid(True, alpha=0.25)
    ax.legend()


def plot_opex_decay_comparison(
    df_decay: pd.DataFrame, ax: Optional[plt.Axes] = None
) -> plt.Axes:
    """OPEX成本随时间的衰减曲线。"""
    if ax is None:
        ensure_style()
        fig, (ax_top, ax_bot) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
        _draw_opex_decay(ax_top, ax_bot, df_decay)
        fig.tight_layout()
        return ax_top

    _draw_opex_decay(ax, None, df_decay)
    return ax


def _draw_opex_decay(
    ax_top: plt.Axes, ax_bot: Optional[plt.Axes], df_decay: pd.DataFrame
) -> None:
    """绘制OPEX衰减的核心逻辑。"""
    years = get_year_values(df_decay)
    colors = get_palette(4)

    # 上图：单位成本
    ax_top.plot(
        years,
        df_decay["Elevator_UnitCost"],
        label="Elevator Unit Cost ($/ton)",
        color=colors[0],
        linewidth=2.6,
    )
    ax_top.plot(
        years,
        df_decay["Rocket_LaunchCost"],
        label="Rocket Unit Cost ($/ton)",
        color=colors[2],
        linewidth=2.6,
    )
    ax_top.set_title("OPEX Cost Decline Over Time (Unit Costs vs Maintenance)")
    ax_top.set_ylabel("Unit Cost (USD)")
    ax_top.grid(True, alpha=0.25)
    ax_top.legend()

    # 下图：固定维护成本
    if ax_bot is not None:
        ax_bot.fill_between(
            years,
            df_decay["Elevator_MaintCost"],
            0,
            color=colors[1],
            alpha=0.18,
            label="Elevator Maintenance (constant)",
        )
        ax_bot.fill_between(
            years,
            df_decay["Rocket_MaintCost"],
            0,
            color=colors[3],
            alpha=0.18,
            label="Rocket Maintenance (constant)",
        )
        ax_bot.set_xlabel("Year")
        ax_bot.set_ylabel("Maintenance (USD/year)")
        ax_bot.yaxis.set_major_formatter(billions_formatter())
        ax_bot.grid(True, alpha=0.25)
        ax_bot.legend()
        return

    ax_top.set_xlabel("Year")
    ax_top.yaxis.set_major_formatter(lambda x, _: f"${x:,.0f}")


def plot_scenario_A_breakdown(df_ports: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """方案A港口分解（堆叠面积）。"""
    if ax is None:
        with plot_context() as ax:
            _draw_scenario_A_breakdown(ax, df_ports)
        return ax

    _draw_scenario_A_breakdown(ax, df_ports)
    return ax


def _draw_scenario_A_breakdown(ax: plt.Axes, df_ports: pd.DataFrame) -> None:
    """绘制方案A港口分解的核心逻辑。"""
    years = get_year_values(df_ports)
    colors = get_palette(3)
    ax.stackplot(
        years,
        df_ports["Port_1"],
        df_ports["Port_2"],
        df_ports["Port_3"],
        labels=["Port 1", "Port 2", "Port 3"],
        colors=colors,
    )
    ax.set_title("Scenario A Port Breakdown")
    ax.set_xlabel("Year")
    ax.set_ylabel("Annual Mass (tons/year)")
    ax.legend(loc="upper left")
    ax.grid(True, alpha=0.3)


def plot_scenario_B_uncertainty(
    df_uncertainty: pd.DataFrame, ax: Optional[plt.Axes] = None
) -> plt.Axes:
    """方案B不确定性带（两条曲线 + 阴影）。"""
    if ax is None:
        with plot_context() as ax:
            _draw_scenario_B_uncertainty(ax, df_uncertainty)
        return ax

    _draw_scenario_B_uncertainty(ax, df_uncertainty)
    return ax


def _draw_scenario_B_uncertainty(ax: plt.Axes, df_uncertainty: pd.DataFrame) -> None:
    """绘制方案B不确定性的核心逻辑。"""
    years = get_year_values(df_uncertainty)
    colors = get_palette(2)

    ax.plot(
        years,
        df_uncertainty["Optimistic_CumMass"],
        label="Optimistic",
        color=colors[0],
        linewidth=2,
    )
    ax.plot(
        years,
        df_uncertainty["Conservative_CumMass"],
        label="Conservative",
        color=colors[1],
        linewidth=2,
    )
    ax.fill_between(
        years,
        df_uncertainty["Conservative_CumMass"],
        df_uncertainty["Optimistic_CumMass"],
        color=colors[0],
        alpha=0.2,
        label="Uncertainty Band",
    )
    ax.set_title("Scenario B Payload Uncertainty")
    ax.set_xlabel("Year")
    ax.set_ylabel("Cumulative Mass (tons)")
    ax.legend()
    ax.grid(True, alpha=0.3)


def plot_pareto_frontier(df_pareto: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """帕累托前沿：时间-成本权衡。"""
    if ax is None:
        with plot_context(figsize=(8, 5)) as ax:
            _draw_pareto_frontier(ax, df_pareto)
        return ax

    _draw_pareto_frontier(ax, df_pareto)
    return ax


def _draw_pareto_frontier(ax: plt.Axes, df_pareto: pd.DataFrame) -> None:
    """绘制帕累托前沿的核心逻辑。"""
    df_clean = df_pareto.dropna(subset=["Completion_Year", "Total_TCO"]).copy()
    df_clean = df_clean.sort_values("Completion_Year")

    colors = get_palette(1)
    ax.scatter(
        df_clean["Completion_Year"],
        df_clean["Total_TCO"],
        color=colors[0],
        label="Strategies",
        marker="o",
        alpha=0.6,
    )
    ax.plot(
        df_clean["Completion_Year"],
        df_clean["Total_TCO"],
        color=colors[0],
        alpha=0.6,
    )

    if not df_clean.empty:
        # 最快方案
        min_year = df_clean["Completion_Year"].min()
        fastest = df_clean[df_clean["Completion_Year"] == min_year].iloc[0]

        # Knee点：距离首尾线最远的点
        years = df_clean["Completion_Year"]
        costs = df_clean["Total_TCO"]
        from utils.math_utils import normalized_distance_to_line

        distances = normalized_distance_to_line(
            years.tolist(), costs.tolist()
        )
        # 使用 iloc 按位置取行，避免索引不连续的问题
        recommended = df_clean.iloc[distances.index(max(distances))]

        ax.scatter(
            [fastest["Completion_Year"]],
            [fastest["Total_TCO"]],
            color="black",
            marker="X",
            s=80,
            label="Fastest",
            zorder=5,
        )
        ax.scatter(
            [recommended["Completion_Year"]],
            [recommended["Total_TCO"]],
            color="red",
            marker="D",
            s=70,
            label="Recommended (Knee)",
            zorder=5,
        )
        ax.annotate(
            "Fastest",
            (fastest["Completion_Year"], fastest["Total_TCO"]),
            textcoords="offset points",
            xytext=(6, -12),
        )
        ax.annotate(
            "Knee",
            (recommended["Completion_Year"], recommended["Total_TCO"]),
            textcoords="offset points",
            xytext=(6, 6),
        )
        ax.annotate(
            f"Best Trade-off\n(Year: {int(recommended['Completion_Year'])}, Cost: ${recommended['Total_TCO']/1e12:.2f}T)",
            (recommended["Completion_Year"], recommended["Total_TCO"]),
            textcoords="offset points",
            xytext=(14, -28),
            ha="left",
        )

    ax.set_title("Pareto Frontier: Cost vs Time")
    ax.set_xlabel("Completion Year (year)")
    ax.set_ylabel("Total TCO (USD)")
    ax.legend()
    ax.grid(True, alpha=0.3)


def plot_hybrid_mix_over_time(
    df_hybrid_detailed: pd.DataFrame, ax: Optional[plt.Axes] = None
) -> plt.Axes:
    """混合方案年度分配（堆叠柱状图）。"""
    if ax is None:
        with plot_context() as ax:
            _draw_hybrid_mix(ax, df_hybrid_detailed)
        return ax

    _draw_hybrid_mix(ax, df_hybrid_detailed)
    return ax


def _draw_hybrid_mix(ax: plt.Axes, df_hybrid_detailed: pd.DataFrame) -> None:
    """绘制混合方案年度分配的核心逻辑。"""
    years = get_year_values(df_hybrid_detailed)
    elevator = df_hybrid_detailed["Elevator_Mass"]
    rocket = df_hybrid_detailed["Rocket_Mass"]
    colors = get_palette(2)

    ax.bar(years, elevator, label="Elevator Mass", color=colors[0])
    ax.bar(years, rocket, bottom=elevator, label="Rocket Mass", color=colors[1])

    ax.set_title("Hybrid Mix Over Time")
    ax.set_xlabel("Year")
    ax.set_ylabel("Mass Transported (tons)")
    ax.legend()
    ax.grid(True, axis="y", alpha=0.3)


def plot_sensitivity_tornado(df_sensitivity: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """龙卷风图：敏感性分析结果。"""
    if ax is None:
        with plot_context(figsize=(12, 5)) as ax_cost:
            fig = ax_cost.figure
            ax_time = fig.add_subplot(1, 2, 2, sharey=None)
            _draw_sensitivity_tornado(ax_cost, ax_time, df_sensitivity)
            return ax_cost

    _draw_sensitivity_tornado(ax, None, df_sensitivity)
    return ax


def _draw_sensitivity_tornado(
    ax_cost: plt.Axes, ax_time: Optional[plt.Axes], df_sensitivity: pd.DataFrame
) -> None:
    """绘制敏感性分析的核心逻辑。"""
    df_cost = df_sensitivity[df_sensitivity["Metric"] == "TCO"].copy()
    df_time = df_sensitivity[df_sensitivity["Metric"] == "Time"].copy()

    # 过滤参数（保持与原代码一致的行为）
    cost_params = ["B: cost_per_launch", "B: payload"]
    time_params = ["B: max_launches", "A: base_capacity", "A: growth_rate_beta"]

    if not df_cost.empty:
        df_cost_filtered = df_cost[df_cost["Parameter"].isin(cost_params)]
        if not df_cost_filtered.empty:
            df_cost = df_cost_filtered
    if not df_time.empty:
        df_time_filtered = df_time[df_time["Parameter"].isin(time_params)]
        if not df_time_filtered.empty:
            df_time = df_time_filtered

    def _prep(df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df["Range"] = df[["Delta_Low", "Delta_High"]].abs().max(axis=1)
        return df.sort_values("Range")

    def _format_cost(v: float) -> str:
        if v is None:
            return ""
        av = abs(v)
        if av >= 1e12:
            return f"{v/1e12:+.2f}T"
        if av >= 1e9:
            return f"{v/1e9:+.2f}B"
        if av >= 1e6:
            return f"{v/1e6:+.2f}M"
        return f"{v:+.0f}"

    def _format_time(v: float) -> str:
        if v is None:
            return ""
        return f"{v:+.1f}y"

    # 成本图
    dfc = _prep(df_cost)
    if not dfc.empty:
        y = dfc["Parameter"]
        low_vals = dfc["Delta_Low"]
        high_vals = dfc["Delta_High"]
        low_colors = ["#2ca02c" if v < 0 else "#d62728" for v in low_vals]
        high_colors = ["#2ca02c" if v < 0 else "#d62728" for v in high_vals]

        ax_cost.barh(y, low_vals, color=low_colors, alpha=0.7, label="Low (-)")
        ax_cost.barh(y, high_vals, color=high_colors, alpha=0.7, label="High (+)")
        ax_cost.axvline(0, color="black", linewidth=1)
        ax_cost.set_title("Sensitivity: Cost Impact")
        ax_cost.set_xlabel("Δ Total TCO (USD)")
        ax_cost.set_ylabel("Parameter")
        ax_cost.grid(True, axis="x", alpha=0.25)

        for idx, val in enumerate(low_vals):
            ax_cost.text(
                val,
                idx,
                _format_cost(val),
                va="center",
                ha="left" if val >= 0 else "right",
                fontsize=8,
            )
        for idx, val in enumerate(high_vals):
            ax_cost.text(
                val,
                idx,
                _format_cost(val),
                va="center",
                ha="left" if val >= 0 else "right",
                fontsize=8,
            )

    ax_cost.legend()

    # 时间图
    if ax_time is not None:
        dft = _prep(df_time)
        if not dft.empty:
            y = dft["Parameter"]
            low_vals = dft["Delta_Low"]
            high_vals = dft["Delta_High"]
            low_colors = ["#2ca02c" if v < 0 else "#d62728" for v in low_vals]
            high_colors = ["#2ca02c" if v < 0 else "#d62728" for v in high_vals]

            ax_time.barh(y, low_vals, color=low_colors, alpha=0.7, label="Low (-)")
            ax_time.barh(y, high_vals, color=high_colors, alpha=0.7, label="High (+)")
            ax_time.axvline(0, color="black", linewidth=1)
            ax_time.set_title("Sensitivity: Schedule Impact")
            ax_time.set_xlabel("Δ Completion Year")
            ax_time.set_ylabel("Parameter")
            ax_time.grid(True, axis="x", alpha=0.25)

            for idx, val in enumerate(low_vals):
                ax_time.text(
                    val,
                    idx,
                    _format_time(val),
                    va="center",
                    ha="left" if val >= 0 else "right",
                    fontsize=8,
                )
            for idx, val in enumerate(high_vals):
                ax_time.text(
                    val,
                    idx,
                    _format_time(val),
                    va="center",
                    ha="left" if val >= 0 else "right",
                    fontsize=8,
                )

        ax_time.legend()


def plot_robustness_boxplot(
    df_monte_carlo: pd.DataFrame, metric: str = "Completion_Year", ax: Optional[plt.Axes] = None
) -> plt.Axes:
    """蒙特卡洛稳健性分析箱线图。"""
    if ax is None:
        with plot_context() as ax:
            _draw_robustness_boxplot(ax, df_monte_carlo, metric)
        return ax

    _draw_robustness_boxplot(ax, df_monte_carlo, metric)
    return ax


def _draw_robustness_boxplot(ax: plt.Axes, df_monte_carlo: pd.DataFrame, metric: str) -> None:
    """绘制箱线图的核心逻辑。"""
    import seaborn as sns

    # 使用蓝色系配色
    colors = get_palette(3)
    scenarios = df_monte_carlo["Scenario"].unique()
    color_map = {scenarios[i]: colors[i % len(colors)] for i in range(len(scenarios))}
    palette_colors = [color_map[s] for s in scenarios]

    sns.boxplot(
        data=df_monte_carlo,
        x="Scenario",
        y=metric,
        ax=ax,
        palette=palette_colors,
        hue="Scenario",
        legend=False,
        width=0.5,
    )
    sns.stripplot(
        data=df_monte_carlo,
        x="Scenario",
        y=metric,
        ax=ax,
        color="black",
        size=3,
        alpha=0.4,
        jitter=True,
    )

    ax.set_title(f"Robustness Distribution ({metric})")
    ax.set_xlabel("Scenario")
    ax.set_ylabel("Completion Year" if metric == "Completion_Year" else "Total TCO (USD)")
    ax.grid(True, axis="y", alpha=0.25)
