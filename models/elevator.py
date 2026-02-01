"""方案A：空间电梯系统模型。"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

from models.base import TransportSystem
from utils.math_utils import apply_decay, calculate_port_weights

if TYPE_CHECKING:
    from config import SimulationConfig


class ElevatorSystem(TransportSystem):
    """方案A：空间电梯，带容量增长与两段运输成本。"""

    def __init__(self, config: SimulationConfig) -> None:
        super().__init__(config)
        self.params = config.scenario_a

    def get_capacity(self, year: int) -> float:
        """返回指定年份的电梯年运力（吨/年）。"""
        if self.params.use_logistic:
            t = year - self.config.start_year
            return self.params.logistic_L / (
                1.0 + math.exp(-self.params.logistic_k * (t - self.params.logistic_t0))
            )

        t = year - self.config.start_year
        growth = 1.0 + self.params.growth_rate_beta * t
        growth_factor = min(growth, self.params.max_growth_factor)
        return self.params.base_capacity_tons_per_year * growth_factor

    def _allocated_capex(self, year: int) -> float:
        """CAPEX分摊规则（当前：仅起始年计入）。"""
        if year == self.config.start_year:
            return self.params.capex_initial
        return 0.0

    def _opex_decay_factor(self, year: int) -> float:
        """OPEX衰减因子。"""
        t = year - self.config.start_year
        return apply_decay(t, self.params.opex_decay_k, self.params.opex_decay_floor_factor)

    def allocate_ports(self, mass_transported: float) -> dict[str, float]:
        """把年运输量按权重分配到3个港口。"""
        weights = calculate_port_weights(list(self.params.port_weights))
        return {
            "Port_1": mass_transported * weights[0],
            "Port_2": mass_transported * weights[1],
            "Port_3": mass_transported * weights[2],
        }

    def calculate_opex(self, year: int, mass_transported: float) -> float:
        """年度OPEX：变动成本 + 固定维护费。"""
        decay = self._opex_decay_factor(year)
        return (
            (self.params.c_lift_per_ton + self.params.c_transfer_per_ton)
            * mass_transported
            * decay
            + self.params.fixed_maintain_per_year
        )

    def opex_breakdown(self, year: int, mass_transported: float) -> dict[str, float]:
        """按组成拆分OPEX，便于画堆叠图。"""
        decay = self._opex_decay_factor(year)
        return {
            "lift": self.params.c_lift_per_ton * mass_transported * decay,
            "transfer": self.params.c_transfer_per_ton * mass_transported * decay,
            "rocket": 0.0,
            "fixed": self.params.fixed_maintain_per_year,
        }

    def calculate_tco(self, year: int, mass_transported: float) -> float:
        """年度TCO = OPEX + CAPEX(若适用)。"""
        return self.calculate_opex(year, mass_transported) + self._allocated_capex(year)
