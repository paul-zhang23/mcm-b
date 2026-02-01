"""可视化包：图表生成工具。"""

from visualize.base import (
    billions_formatter,
    format_billions,
    format_millions,
    format_millions_1f,
    format_trillions,
    get_palette,
    millions_1f_formatter,
    millions_formatter,
    plot_context,
    save_plot,
    trillions_formatter,
)
from visualize.plots import (
    plot_annual_throughput,
    plot_cumulative_delivery,
    plot_elevator_growth_comparison,
    plot_hybrid_cost_composition,
    plot_hybrid_mix_over_time,
    plot_opex_decay_comparison,
    plot_pareto_frontier,
    plot_rocket_growth,
    plot_scenario_A_breakdown,
    plot_scenario_B_uncertainty,
    plot_sensitivity_tornado,
    plot_tco_comparison,
    plot_robustness_boxplot,
)

__all__ = [
    # 基础工具
    "save_plot",
    "plot_context",
    "get_palette",
    "billions_formatter",
    "trillions_formatter",
    "millions_formatter",
    "millions_1f_formatter",
    # 绘图函数
    "plot_cumulative_delivery",
    "plot_annual_throughput",
    "plot_hybrid_cost_composition",
    "plot_tco_comparison",
    "plot_elevator_growth_comparison",
    "plot_rocket_growth",
    "plot_opex_decay_comparison",
    "plot_scenario_A_breakdown",
    "plot_scenario_B_uncertainty",
    "plot_pareto_frontier",
    "plot_hybrid_mix_over_time",
    "plot_sensitivity_tornado",
    "plot_robustness_boxplot",
]
