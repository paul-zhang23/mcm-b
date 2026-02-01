from __future__ import annotations

"""绘图工具：用于展示仿真与分析结果。"""

from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.ticker import FuncFormatter


def _ensure_style() -> None:
    # 全局风格设置，保证统一与专业视觉。
    sns.set_theme(style="whitegrid")


def _palette(n: int) -> list:
    # 色盲友好配色，适合多序列对比。
    return sns.color_palette("colorblind", n_colors=n)


def _year_values(df: pd.DataFrame) -> pd.Series:
    # 支持两种数据格式：Year 为索引或 Year 为列。
    return df.index if df.index.name == "Year" else df["Year"]


def plot_cumulative_delivery(
    df: pd.DataFrame, target_mass: float, ax: Optional[plt.Axes] = None
) -> plt.Axes:
    """
    累计交付曲线（S-curve）。
    - df：仿真结果（含 Scenario/Year/Cumulative_Mass）
    - target_mass：目标总量（用于画水平线）
    """
    # 累计交付曲线（S曲线）对比。
    _ensure_style()
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 5))

    scenarios = list(df["Scenario"].unique())
    colors = _palette(len(scenarios))
    for idx, scenario in enumerate(scenarios):
        data = df[df["Scenario"] == scenario]
        # 线条 + 轻微填充，突出累计规模。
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
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x/1e6:.0f}M"))
    ax.legend()
    return ax


def plot_annual_throughput(df: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """
    年度吞吐量曲线。
    - df：仿真结果（含 Scenario/Year/Annual_Mass）
    """
    # 年度吞吐量对比，体现不同方案运力形态。
    _ensure_style()
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 5))

    scenarios = list(df["Scenario"].unique())
    colors = _palette(len(scenarios))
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
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x/1e6:.1f}M"))
    ax.legend()
    return ax


def plot_hybrid_cost_composition(df: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """
    混合方案成本构成（堆叠面积）。
    - 需要 df 中包含 OPEX_Lift / OPEX_Transfer / OPEX_Rocket
    """
    # 方案C成本构成（提升/转运/发射）。
    _ensure_style()
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 5))

    hybrid = df[df["Scenario"] == "Scenario C"]
    years = hybrid["Year"]
    lift = hybrid["OPEX_Lift"]
    transfer = hybrid["OPEX_Transfer"]
    rocket = hybrid["OPEX_Rocket"]
    fixed = hybrid["OPEX_Fixed"]

    colors = _palette(4)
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
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"${x/1e9:.1f}B"))
    ax.legend(loc="upper left")
    return ax


def plot_tco_comparison(df: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """
    各方案总成本对比（柱状图）。
    - df 中应包含 Scenario 与 TCO
    """
    # 各方案项目总成本对比。
    _ensure_style()
    if ax is None:
        _, ax = plt.subplots(figsize=(7, 5))

    totals = df.groupby("Scenario", sort=False)["TCO"].sum()
    colors = _palette(len(totals.index))
    bars = ax.bar(totals.index, totals.values, color=colors, alpha=0.9)
    ax.set_title("Total Cost to Complete (TCO)")
    ax.set_xlabel("Scenario")
    ax.set_ylabel("Total Cost (USD)")
    ax.grid(True, axis="y", alpha=0.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"${x/1e12:.2f}T"))
    for bar, value in zip(bars, totals.values):
        # 在柱子上标注格式化后的总成本。
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"${value/1e12:.2f}T",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    return ax


def plot_elevator_growth_comparison(
    df_growth: pd.DataFrame, ax: Optional[plt.Axes] = None
) -> plt.Axes:
    """
    展示电梯运力的 Logistic 增长曲线（聚焦弯曲形态）。
    - df_growth 需要 Year, Logistic_Capacity
    """
    _ensure_style()
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 5))

    years = _year_values(df_growth)
    colors = _palette(1)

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

    # 缩放 y 轴范围，放大曲率细节
    ymin = float(df_growth["Logistic_Capacity"].min())
    ymax = float(df_growth["Logistic_Capacity"].max())
    pad = max(1.0, (ymax - ymin) * 0.08)
    ax.set_ylim(ymin - pad, ymax + pad)

    ax.set_title("Elevator Capacity Growth (Logistic)")
    ax.set_xlabel("Year")
    ax.set_ylabel("Capacity (tons/year)")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x/1e6:.3f}M"))
    ax.grid(True, alpha=0.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend()
    return ax


def plot_rocket_growth(df_growth: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """
    火箭年运力的 Logistic 增长曲线。
    - df_growth 需要 Year, Logistic_Capacity
    """
    _ensure_style()
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 5))

    years = _year_values(df_growth)
    colors = _palette(1)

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
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x/1e6:.3f}M"))
    ax.grid(True, alpha=0.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend()
    return ax


def plot_opex_decay_comparison(
    df_decay: pd.DataFrame, ax: Optional[plt.Axes] = None
) -> plt.Axes:
    """
    ?? OPEX ????????????
    - ????????$/ton, $/launch?
    - ???????$/year?????????????
    - df_decay ?? Year, Elevator_UnitCost, Elevator_MaintCost,
      Rocket_LaunchCost, Rocket_MaintCost
    """
    _ensure_style()
    if ax is None:
        fig, (ax_top, ax_bot) = plt.subplots(
            2, 1, figsize=(9, 7), sharex=True, gridspec_kw={"height_ratios": [2, 1]}
        )
    else:
        ax_top = ax
        ax_bot = None

    years = _year_values(df_decay)
    colors = _palette(4)

    # ??????????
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
    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.legend()

    # ??????????????????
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
        ax_bot.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"${x/1e9:.2f}B"))
        ax_bot.grid(True, alpha=0.25)
        ax_bot.spines["top"].set_visible(False)
        ax_bot.spines["right"].set_visible(False)
        ax_bot.legend()
        return ax_top

    ax_top.set_xlabel("Year")
    ax_top.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"${x:,.0f}"))
    return ax_top
def plot_scenario_A_breakdown(df_ports: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """
    方案A港口分解（堆叠面积）。
    - df_ports 需要 Port_1/Port_2/Port_3
    """
    # 方案A：三港口年度分担比例。
    _ensure_style()
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 5))

    years = _year_values(df_ports)
    colors = _palette(3)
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
    return ax


def plot_scenario_B_uncertainty(
    df_uncertainty: pd.DataFrame, ax: Optional[plt.Axes] = None
) -> plt.Axes:
    """
    方案B不确定性带（两条曲线 + 阴影）。
    - df_uncertainty 需要 Optimistic_CumMass / Conservative_CumMass
    """
    # 方案B不确定性：乐观/保守累计量与置信带。
    _ensure_style()
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 5))

    years = _year_values(df_uncertainty)
    colors = _palette(2)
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
    return ax


def plot_pareto_frontier(df_pareto: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """
    帕累托前沿：时间-成本权衡。
    - df_pareto 需要 Completion_Year / Total_TCO
    """
    # 帕累托前沿：时间-成本权衡关系。
    _ensure_style()
    if ax is None:
        _, ax = plt.subplots(figsize=(8, 5))

    df_clean = df_pareto.dropna(subset=["Completion_Year", "Total_TCO"]).copy()
    df_clean = df_clean.sort_values("Completion_Year")

    colors = _palette(1)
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
        # ?????????????
        min_year = df_clean["Completion_Year"].min()
        fastest = df_clean[df_clean["Completion_Year"] == min_year].iloc[0]

        # ??????????????????
        years = df_clean["Completion_Year"]
        costs = df_clean["Total_TCO"]
        year_norm = (years - years.min()) / max(1.0, years.max() - years.min())
        cost_norm = (costs - costs.min()) / max(1.0, costs.max() - costs.min())
        x1, y1 = float(year_norm.iloc[0]), float(cost_norm.iloc[0])
        x2, y2 = float(year_norm.iloc[-1]), float(cost_norm.iloc[-1])
        denom = ((y2 - y1) ** 2 + (x2 - x1) ** 2) ** 0.5
        if denom == 0:
            recommended = df_clean.iloc[0]
        else:
            distances = ((y2 - y1) * year_norm - (x2 - x1) * cost_norm + x2 * y1 - y2 * x1).abs() / denom
            recommended = df_clean.loc[distances.idxmax()]

        ax.scatter(
            [fastest["Completion_Year"]],
            [fastest["Total_TCO"]],
            color="black",
            marker="X",
            s=80,
            label="Fastest",
        )
        ax.scatter(
            [recommended["Completion_Year"]],
            [recommended["Total_TCO"]],
            color="red",
            marker="D",
            s=70,
            label="Recommended (Knee)",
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
    return ax


def plot_hybrid_mix_over_time(
    df_hybrid_detailed: pd.DataFrame, ax: Optional[plt.Axes] = None
) -> plt.Axes:
    """
    混合方案年度分配（堆叠柱状图）。
    - df_hybrid_detailed 需要 Elevator_Mass / Rocket_Mass
    """
    # 方案C年度分配：电梯 vs 火箭。
    _ensure_style()
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 5))

    years = _year_values(df_hybrid_detailed)
    elevator = df_hybrid_detailed["Elevator_Mass"]
    rocket = df_hybrid_detailed["Rocket_Mass"]
    colors = _palette(2)

    ax.bar(years, elevator, label="Elevator Mass", color=colors[0])
    ax.bar(years, rocket, bottom=elevator, label="Rocket Mass", color=colors[1])

    ax.set_title("Hybrid Mix Over Time")
    ax.set_xlabel("Year")
    ax.set_ylabel("Mass Transported (tons)")
    ax.legend()
    ax.grid(True, axis="y", alpha=0.3)
    return ax



def plot_sensitivity_tornado(df_sensitivity: pd.DataFrame, ax: Optional[plt.Axes] = None) -> plt.Axes:
    """
    Tornado ???????????????????????
    ?? df_sensitivity ???Parameter, Metric, Delta_Low, Delta_High
    """
    _ensure_style()
    if ax is None:
        fig, (ax_cost, ax_time) = plt.subplots(1, 2, figsize=(12, 5), sharey=False)
    else:
        ax_cost = ax
        ax_time = None

    df_cost = df_sensitivity[df_sensitivity["Metric"] == "TCO"].copy()
    df_time = df_sensitivity[df_sensitivity["Metric"] == "Time"].copy()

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

    def _prep(df):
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

    # ????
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
        ax_cost.set_xlabel("? Total TCO (USD)")
        ax_cost.set_ylabel("Parameter")
        ax_cost.grid(True, axis="x", alpha=0.25)
        ax_cost.spines["top"].set_visible(False)
        ax_cost.spines["right"].set_visible(False)

        for idx, val in enumerate(low_vals):
            ax_cost.text(val, idx, _format_cost(val), va="center", ha="left" if val >= 0 else "right", fontsize=8)
        for idx, val in enumerate(high_vals):
            ax_cost.text(val, idx, _format_cost(val), va="center", ha="left" if val >= 0 else "right", fontsize=8)

    if ax_time is None:
        ax_cost.legend()
        return ax_cost

    # ????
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
        ax_time.set_xlabel("? Completion Year")
        ax_time.set_ylabel("Parameter")
        ax_time.grid(True, axis="x", alpha=0.25)
        ax_time.spines["top"].set_visible(False)
        ax_time.spines["right"].set_visible(False)

        for idx, val in enumerate(low_vals):
            ax_time.text(val, idx, _format_time(val), va="center", ha="left" if val >= 0 else "right", fontsize=8)
        for idx, val in enumerate(high_vals):
            ax_time.text(val, idx, _format_time(val), va="center", ha="left" if val >= 0 else "right", fontsize=8)

    ax_cost.legend()
    ax_time.legend()
    return ax_cost


def plot_robustness_boxplot(df_monte_carlo: pd.DataFrame, metric: str = "Completion_Year", ax: Optional[plt.Axes] = None) -> plt.Axes:
    """
    ?????????????
    """
    _ensure_style()
    if ax is None:
        _, ax = plt.subplots(figsize=(9, 5))

    sns.boxplot(data=df_monte_carlo, x="Scenario", y=metric, ax=ax, palette="Set2", width=0.5)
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

    ax.set_title("Robustness Distribution ({})".format(metric))
    ax.set_xlabel("Scenario")
    ax.set_ylabel("Completion Year" if metric == "Completion_Year" else "Total TCO (USD)")
    ax.grid(True, axis="y", alpha=0.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return ax
